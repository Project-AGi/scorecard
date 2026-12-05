sh
# 1. install dependencies and create the Aidon home
./setup.sh

# 2. put YOUR endpoint, API key, and model name into $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. start it
./launch.sh                    # WebUI on http://127.0.0.1:8765/
./launch.sh --cli              # conversational command-line chat
./launch.sh goal "Plan a dinner for two"

# or run the entry point directly
python -m src.system.main goal "Plan a dinner for two"