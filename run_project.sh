#!/bin/bash
set -e
cd "$(dirname "$0")"
exec ./job_hunter_env/bin/python main.py "$@"
