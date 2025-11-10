#!/bin/bash
# Fix Docker DNS connectivity issues in WSL2

echo "Creating Docker daemon configuration with DNS settings..."

# Create Docker config directory if it doesn't exist
sudo mkdir -p /etc/docker

# Create daemon.json with DNS settings
sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"],
  "dns-opts": ["ndots:0"],
  "dns-search": ["."]
}
EOF

echo "Docker DNS configuration created."
echo ""
echo "Restarting Docker service..."

# Restart Docker service
if command -v systemctl &> /dev/null; then
    sudo systemctl restart docker
elif command -v service &> /dev/null; then
    sudo service docker restart
else
    echo "Warning: Could not restart Docker automatically."
    echo "Please restart Docker Desktop manually."
fi

echo ""
echo "Done! Try building again with: docker-compose build frontend"
