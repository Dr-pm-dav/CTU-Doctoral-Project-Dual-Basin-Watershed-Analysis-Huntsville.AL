#!/usr/bin/env bash
# SHAD-RD Dashboard Launcher (Linux / macOS)
# Run from the project root: ./launch_dashboard.sh

if ! command -v streamlit &>/dev/null; then
    echo "Installing dashboard dependencies..."
    pip install -r app/requirements.txt
fi

echo ""
echo "============================================="
echo " SHAD-RD Interactive Dashboard"
echo " Open browser to: http://localhost:8501"
echo "============================================="
echo ""

streamlit run app/streamlit_dashboard.py \
  --server.port 8501 \
  --browser.gatherUsageStats false
