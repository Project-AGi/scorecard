sh
# 1. Set up the project and create the Aidon home
./setup.sh

# 2. Fill in your own endpoint, key, and model name
#    in $AIDON_HOME/.env

# 3. Start the WebUI (http://127.0.0.1:8765/)
./launch.sh

# ...or start a conversational command-line chat
./launch.sh --cli

# ...or run a single goal directly
./launch.sh goal "Plan a dinner for two"