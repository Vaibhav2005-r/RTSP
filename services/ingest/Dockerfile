FROM python:3.9-slim

# Install FFmpeg
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# 1. Create a non-root user and group
RUN groupadd -r appgroup && useradd -r -g appgroup -m appuser

# 2. Set the working directory
WORKDIR /home/appuser/app

# 3. Copy application files from the build context
COPY requirements.txt ./
COPY main.py ./

# 4. Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 5. Create the output directory and set ownership
RUN mkdir hls && chown -R appuser:appgroup /home/appuser/app

# 6. Switch to the non-root user
USER appuser