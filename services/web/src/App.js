import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import videojs from 'video.js';
import 'video.js/dist/video-js.css';
import './App.css';

const VideoPlayer = ({ options, onReady }) => {
  const videoRef = useRef(null);
  const playerRef = useRef(null);

  useEffect(() => {
    if (!playerRef.current) {
      const videoElement = videoRef.current;
      if (!videoElement) return;

      const player = playerRef.current = videojs(videoElement, options, () => {
        console.log("Player is ready");
        onReady && onReady(player);
      });
    }
  }, [options, onReady]);

  useEffect(() => {
    const player = playerRef.current;
    return () => {
      if (player && !player.isDisposed()) {
        player.dispose();
        playerRef.current = null;
      }
    };
  }, []);

  return (
    <div data-vjs-player>
      <video ref={videoRef} className="video-js vjs-big-play-centered" />
    </div>
  );
};

function App() {
    const [rtspUrl, setRtspUrl] = useState('');
    const [streamUrl, setStreamUrl] = useState(null);
    const [message, setMessage] = useState('');
    const playerRef = useRef(null);

    const videoJsOptions = {
      autoplay: true,
      controls: true,
      responsive: true,
      fluid: true,
      sources: [{
        src: streamUrl,
        type: 'application/x-mpegURL'
      }]
    };

    const handlePlayerReady = (player) => {
      playerRef.current = player;
      player.on('waiting', () => {
        console.log('player is waiting');
      });
      player.on('dispose', () => {
        console.log('player will dispose');
      });
    };

    const handleIngest = async (e) => {
      e.preventDefault();
      setMessage('Starting stream...');
      setStreamUrl(null);

      try {
        await axios.post('http://localhost:8001/ingest', { rtsp_url: rtspUrl }, {
          headers: { 'Content-Type': 'application/json' }
        });

        setMessage('Stream started. It may take a few moments for the video to appear.');
        setTimeout(() => {
          setStreamUrl(`http://localhost:8080/hls/stream.m3u8?t=${new Date().getTime()}`);
        }, 3000);

      } catch (error) {
        console.error('Error starting ingest:', error);
        setMessage(`Error: ${error.response?.data?.detail || error.message}`);
      }
    };

    return (
        <div className="App">
            <header className="App-header">
                <h1>RTSP Livestream Player</h1>
                <form onSubmit={handleIngest} className="ingest-form">
                    <input
                        type="text"
                        value={rtspUrl}
                        onChange={(e) => setRtspUrl(e.target.value)}
                        placeholder="Enter RTSP URL"
                        required
                    />
                    <button type="submit">Play Stream</button>
                </form>
                {message && <p>{message}</p>}
                <div className="video-container">
                  {streamUrl && (
                    <VideoPlayer 
                      options={{...videoJsOptions, sources: [{src: streamUrl, type: 'application/x-mpegURL'}]}} 
                      onReady={handlePlayerReady} 
                    />
                  )}
                </div>
            </header>
        </div>
    );
}

export default App;