import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import videojs from 'video.js';
import 'video.js/dist/video-js.css';
import './App.css';

// --- VideoPlayer Component ---
// A reusable wrapper around the Video.js player.
const VideoPlayer = ({ options, onReady }) => {
  const videoRef = useRef(null);
  const playerRef = useRef(null);

  useEffect(() => {
    // Make sure Video.js player is only initialized once
    if (!playerRef.current) {
      const videoElement = videoRef.current;
      if (!videoElement) return;

      const player = playerRef.current = videojs(videoElement, options, () => {
        console.log("Player is ready");
        onReady && onReady(player);
      });
    }
  }, [options, onReady]);

  // Dispose the Video.js player when the component unmounts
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


// --- Main App Component ---
function App() {
    const [rtspUrl, setRtspUrl] = useState('');
    const [streamUrl, setStreamUrl] = useState(null);
    const [message, setMessage] = useState('');
    const playerRef = useRef(null);

    // Configuration for the Video.js player
    const videoJsOptions = {
      autoplay: true,
      controls: true,
      responsive: true,
      fluid: true,
      sources: [{
        src: streamUrl,
        type: 'application/x-mpegURL' // The type for HLS streams
      }]
    };

    // Callback for when the player is ready
    const handlePlayerReady = (player) => {
      playerRef.current = player;
      player.on('waiting', () => {
        console.log('player is waiting');
      });
      player.on('dispose', () => {
        console.log('player will dispose');
      });
    };

    // Form submission handler to start the stream
    const handleIngest = async (e) => {
      e.preventDefault();
      setMessage('Starting stream...');
      setStreamUrl(null); // Clear previous stream

      try {
        // Send the RTSP URL to the ingest service.
        // This is the corrected, full URL.
        await axios.post('http://localhost:8001/ingest', { rtsp_url: rtspUrl }, {
          headers: { 'Content-Type': 'application/json' }
        });

        setMessage('Stream started. It may take a few moments for the video to appear.');
        
        // The HLS stream will be available at the media-server's URL.
        // We add a timestamp to the URL to break browser caching and ensure the new stream is loaded.
        setTimeout(() => {
          setStreamUrl(`http://localhost:8080/hls/stream.m3u8?t=${new Date().getTime()}`);
        }, 3000); // Wait 3 seconds for FFmpeg to generate the first segments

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
                  {/* The VideoPlayer component is only rendered when streamUrl is set */}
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