#!/bin/bash

echo "... Starting ..."

# 检查并杀死占用 8005 端口的程序
PORT=8000
PID=$(lsof -t -i :$PORT)
if [ -n "$PID" ]; then
  echo "Killing process running on port $PORT (PID: $PID)..."
  kill -9 $PID
fi

# 启动 FastAPI 服务
echo "... Starting ..."
nohup uvicorn main:app --host 0.0.0.0 --port 8000 > nohup.log 2>&1 &

echo "Ending"