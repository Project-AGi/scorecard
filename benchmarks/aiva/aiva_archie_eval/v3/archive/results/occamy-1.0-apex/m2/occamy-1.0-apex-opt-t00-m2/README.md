sh
# Clone and run the setup script
./setup.sh

# Configure your endpoint, API key, and model name in the environment file
# (located at $AIDON_HOME/.env)

# Start the WebUI in your browser
./launch.sh            # WebUI at http://127.0.0.1:8765/

# Or use the conversational command-line interface
./launch.sh --cli

# Or hand it a goal directly
./launch.sh goal "Plan a dinner for two"