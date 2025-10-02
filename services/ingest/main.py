import subprocess
import os
import threading
import sys
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Ingest Service")

origins = [ "http://localhost:3000" ]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

ffmpeg_process = None

@app.get("/")
def health_check():
    return {"status": "ok"}

class StreamRequest(BaseModel):
    rtsp_url: str

def log_ffmpeg_output(pipe, pipe_name):
    try:
        for line in iter(pipe.readline, b''):
            print(f"[ffmpeg-{pipe_name}] {line.decode('utf-8', errors='ignore').strip()}", flush=True)
    finally:
        pipe.close()

@app.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
async def start_ingest(stream_request: StreamRequest):
    global ffmpeg_process
    if ffmpeg_process and ffmpeg_process.poll() is None:
        ffmpeg_process.kill()
        ffmpeg_process.wait()

    # Increase timeout to 30 seconds for slow networks
    probe_command = ['ffprobe', '-v', 'error', '-rtsp_transport', 'tcp', '-i', stream_request.rtsp_url, '-show_streams']
    try:
        probe_result = subprocess.run(probe_command, capture_output=True, text=True, timeout=30)
        if probe_result.returncode != 0:
            error_message = probe_result.stderr.strip()
            raise HTTPException(status_code=400, detail=f"Invalid/unreachable RTSP stream. FFprobe error: {error_message}")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Connection to RTSP stream timed out after 30 seconds.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred during ffprobe: {e}")

    hls_output_dir = "/home/appuser/app/hls/"
    os.makedirs(hls_output_dir, exist_ok=True)
    for f in os.listdir(hls_output_dir):
        os.remove(os.path.join(hls_output_dir, f))

    command = ['ffmpeg', '-rtsp_transport', 'tcp', '-i', stream_request.rtsp_url, '-c:v', 'copy', '-c:a', 'aac', '-f', 'hls', '-hls_time', '4', '-hls_list_size', '5', '-hls_flags', 'delete_segments', os.path.join(hls_output_dir, 'stream.m3u8')]
    
    ffmpeg_process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    threading.Thread(target=log_ffmpeg_output, args=(ffmpeg_process.stdout, 'stdout')).start()
    threading.Thread(target=log_ffmpeg_output, args=(ffmpeg_process.stderr, 'stderr')).start()

    return {"message": "Stream ingestion process started."}