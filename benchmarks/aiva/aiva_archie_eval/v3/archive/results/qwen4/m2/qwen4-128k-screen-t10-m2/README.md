sh
# 1. Set up the Aidon home and dependencies
./setup.sh

# 2. Put your endpoint, API key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Run it
./launch.sh                                        # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                                  # conversational command-line chat
./launch.sh goal "Plan a dinner for two"           # single-shot goal from the shell