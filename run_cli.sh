#!/bin/bash
# Wrapper script to run podforger_cli.py commands inside Docker container

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Docker containers are running
if ! docker ps | grep -q podforger_worker; then
    echo -e "${RED}Error: podforger_worker container is not running${NC}"
    echo "Start containers with: cd backend && docker-compose up -d"
    exit 1
fi

# Copy CLI script into worker container temporarily
CONTAINER_CLI_PATH="/tmp/podforger_cli.py"
echo -e "${YELLOW}Copying CLI script to worker container...${NC}"
docker cp podforger_cli.py podforger_worker:$CONTAINER_CLI_PATH

# Execute the CLI command with all passed arguments
echo -e "${GREEN}Executing: python $CONTAINER_CLI_PATH $@${NC}"
docker exec podforger_worker python $CONTAINER_CLI_PATH "$@"

# Capture exit code
EXIT_CODE=$?

# Cleanup
docker exec podforger_worker rm -f $CONTAINER_CLI_PATH

exit $EXIT_CODE
