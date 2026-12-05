sh
# Clone the repository, then:
./setup.sh

# Create your environment configuration (endpoint, API keys, model names):
#   $AIDON_HOME/.env

# Start the WebUI at http://127.0.0.1:8765/
./launch.sh

# Or run a conversational command-line session
./launch.sh --cli

# Alternative: run directly through Python
python -m src.system.main goal "..."