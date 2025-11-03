#!/bin/bash
# Setup script for Project B (Optimized Implementation)

echo "=========================================="
echo "Setting up Project B - Optimized Implementation"
echo "=========================================="

# Create necessary directories
mkdir -p logs
mkdir -p performance
mkdir -p data

# Install Python dependencies
echo "Installing dependencies..."
pip install -r requirements_optimized.txt

echo "Setup complete!"
echo "Run tests with: ./run_tests.sh or bash run_tests.sh"
