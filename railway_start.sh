#!/bin/sh
# Start both API and Streamlit frontend for Railway single-service deployment
uvicorn irp_app.main:app --host 0.0.0.0 --port "${PORT:-8000}" &
streamlit run irp_frontend/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true &
wait
