#!/bin/bash
python -c "from app import init_db; init_db(); print('DB initialized')"
exec gunicorn app:app --bind 0.0.0.0:$PORT
