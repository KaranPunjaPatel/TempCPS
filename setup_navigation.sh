#!/bin/bash
# Setup script for VFH* Navigation Package
# This script integrates the navigation_pkg into your BARN Challenge workspace

set -e  # Exit on error

echo ""
echo "========================================"
echo "VFH* Navigation Package Setup"
echo "========================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the right directory
if [ ! -f "run.py" ]; then
    echo -e "${RED}Error: run.py not found. Please run this script from the-barn-challenge directory.${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Found run.py - correct directory"

# Find the catkin workspace
if [ -z "$JACKAL_WS" ]; then
    # Try to find it automatically
    if [ -d "../../devel/setup.bash" ]; then
        JACKAL_WS="$(cd ../.. && pwd)"
        echo -e "${YELLOW}!${NC} Auto-detected workspace: $JACKAL_WS"
    else
        read -p "Enter path to your jackal_ws (catkin workspace): " JACKAL_WS
    fi
fi

# Verify the workspace exists
if [ ! -d "$JACKAL_WS/src" ]; then
    echo -e "${RED}Error: $JACKAL_WS/src not found. Invalid workspace path.${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Using workspace: $JACKAL_WS"

# Check if navigation_pkg already exists
if [ -d "$JACKAL_WS/src/navigation_pkg" ]; then
    echo -e "${YELLOW}!${NC} navigation_pkg already exists in workspace"
    read -p "Overwrite? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled."
        exit 0
    fi
    rm -rf "$JACKAL_WS/src/navigation_pkg"
fi

# Copy navigation_pkg to workspace
echo "Copying navigation_pkg to workspace..."
cp -r navigation_pkg "$JACKAL_WS/src/"
echo -e "${GREEN}✓${NC} Copied navigation_pkg"

# Make Python scripts executable
chmod +x "$JACKAL_WS/src/navigation_pkg/scripts/"*.py
echo -e "${GREEN}✓${NC} Made scripts executable"

# Check Python dependencies
echo ""
echo "Checking Python dependencies..."
python3 -c "import transforms3d" 2>/dev/null && echo -e "${GREEN}✓${NC} transforms3d" || echo -e "${RED}✗${NC} transforms3d (missing)"
python3 -c "import skfuzzy" 2>/dev/null && echo -e "${GREEN}✓${NC} scikit-fuzzy" || echo -e "${RED}✗${NC} scikit-fuzzy (missing)"
python3 -c "import scipy" 2>/dev/null && echo -e "${GREEN}✓${NC} scipy" || echo -e "${RED}✗${NC} scipy (missing)"
python3 -c "import networkx" 2>/dev/null && echo -e "${GREEN}✓${NC} networkx" || echo -e "${RED}✗${NC} networkx (missing)"

# Offer to install missing dependencies
if ! python3 -c "import transforms3d, skfuzzy, scipy, networkx" 2>/dev/null; then
    echo ""
    echo -e "${YELLOW}Some Python dependencies are missing.${NC}"
    read -p "Install them now? (Y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        pip3 install transforms3d scikit-fuzzy scipy networkx --break-system-packages || pip3 install transforms3d scikit-fuzzy scipy networkx
        echo -e "${GREEN}✓${NC} Installed Python dependencies"
    fi
fi

# Build the workspace
echo ""
echo "Building catkin workspace..."
cd "$JACKAL_WS"
catkin_make
echo -e "${GREEN}✓${NC} Workspace built successfully"

# Source the setup file
source "$JACKAL_WS/devel/setup.bash"
echo -e "${GREEN}✓${NC} Sourced workspace"

echo ""
echo "========================================"
echo -e "${GREEN}Setup Complete!${NC}"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Source your workspace:"
echo "   source $JACKAL_WS/devel/setup.bash"
echo ""
echo "2. Test the navigation:"
echo "   cd $(pwd)/src/the-barn-challenge"
echo "   python3 run.py --world_idx 0 --gui"
echo ""
echo "3. Run full test suite:"
echo "   ./test.sh"
echo ""
echo "See NAVIGATION_INTEGRATION_GUIDE.md for detailed documentation."
echo ""
