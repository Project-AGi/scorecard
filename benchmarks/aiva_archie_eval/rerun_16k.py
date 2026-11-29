"""Sequential local Archie rerun with 16K output and 32K context.

Uses the previously calibrated launch commands in a supplied shell script.
Only terminates servers started by this process. Saves every run separately.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import shlex
import signal
import socket
import subprocess
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RS = Path('/home/oppa-ai/RustingStrata/target/release/rustingstrata')
LLAMA = Path('/home/oppa-ai/llama.cpp/build/bin/llama-server')
PYTHON = ROOT / 'AIVA/.venv/bin/python'
PORT = 18081


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def ready(process, alias):
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline and process.poll() is None:
        request = urllib.request.Request(
            f'http://127.0.0.1:{PORT}/v1/chat/completions',
            data=json.dumps({'model': alias, 'messages': [{'role': 'user', 'content': 'hi'}],
                             'max_tokens': 1, 'temperature': 0}).encode(),
            headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                if json.load(response).get('choices'):
                    return True
        except Exception:
            time.sleep(3)
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--launch-source', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', PORT))
    args.output.mkdir(parents=True, exist_ok=False)
    launches = []
    source = args.launch_source.read_text().replace('\\\n', ' ')
    for line in source.splitlines():
        if not line.startswith('run_rs '):
            continue
        _, label, model, mmproj, alias, *extra = shlex.split(line)
        command = [str(RS), 'serve', '--model', model, '--mmproj', mmproj,
                   '--gpu', '--device', '0,1', '--kv', 'f16', '--addr', f'127.0.0.1:{PORT}',
                   '--ctx', '32768', '--alias', alias, '--thinking-budget', '2048', *extra]
        launches.append((label, alias, 'rustingstrata', command))
    launches.append(('bonsai-archie', 'bonsai-archie', 'llamacpp', [
        str(LLAMA), '-m', '/home/oppa-ai/Downloads/models/bonsai-2.5-27b/Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf',
        '--mmproj', '/home/oppa-ai/Downloads/models/bonsai-2.5-27b/Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf',
        '--host', '127.0.0.1', '--port', str(PORT), '-c', '32768', '-ngl', '99',
        '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0', '-a', 'bonsai-archie']))
    (args.output / 'plan.json').write_text(json.dumps(launches, indent=2))
    summary = args.output / 'summary.csv'
    with summary.open('w') as stream:
        csv.writer(stream).writerow(['model', 'status', 'elapsed_s', 'generation_s', 'passed', 'total'])
    for label, alias, backend, command in launches:
        out = args.output / label
        out.mkdir()
        (out / 'launch.json').write_text(json.dumps(command, indent=2))
        started = time.perf_counter()
        print(f'START {label}', flush=True)
        status = 'start_failed'
        with (out / 'server.log').open('w') as log:
            server = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                if ready(server, alias):
                    cmd = [str(PYTHON), str(HERE / 'archie_eval.py'),
                           '--base-url', f'http://127.0.0.1:{PORT}/v1', '--model', alias,
                           '--label', label, '--output', str(out), '--max-tokens', '16384',
                           '--request-timeout', '1800', '--backend', backend, '--reasoning-budget', '2048']
                    cmd += ['--no-reasoning-effort'] if backend == 'rustingstrata' else ['--reasoning-effort', 'medium']
                    with (out / 'eval.log').open('w') as evaluation:
                        try:
                            result = subprocess.run(cmd, stdout=evaluation, stderr=subprocess.STDOUT, timeout=2000)
                            status = 'ok' if result.returncode == 0 else f'failed:{result.returncode}'
                        except subprocess.TimeoutExpired:
                            status = 'timeout'
            finally:
                stop(server)
        generation, passed, total = None, None, None
        if (out / 'generation.json').exists():
            generation = json.loads((out / 'generation.json').read_text())['elapsed_s']
        checks = out / f'{label}.checks.json'
        if checks.exists():
            report = json.loads(checks.read_text())
            passed, total = report['passed'], report['total']
        elapsed = round(time.perf_counter() - started, 2)
        with summary.open('a') as stream:
            csv.writer(stream).writerow([label, status, elapsed, generation, passed, total])
        print(f'DONE {label}: {status}, {passed}/{total}, {elapsed}s', flush=True)
    print('COMPLETE', flush=True)


if __name__ == '__main__':
    main()
