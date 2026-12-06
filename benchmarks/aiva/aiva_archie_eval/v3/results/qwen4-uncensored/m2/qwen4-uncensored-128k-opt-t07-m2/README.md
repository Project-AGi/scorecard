sh
# 1. Set up the Aidon home and dependencies
./setup.sh

# 2. Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Start the WebUI — http://127.0.0.1:8765/
./launch.sh

# 3'. Or a conversational command-line chat
./launch.sh --cli

# 3''. Or run a single goal directly
./launch.sh goal "Plan a dinner for two"