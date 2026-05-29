import { useEffect, useState, useRef, useMemo } from "react";
import "./App.css";

function AnimatedNumber({ value }) {
  const [display, setDisplay] = useState(value);
  const prev = useRef(value);

  useEffect(() => {
    if (prev.current === value) return;
    const start = prev.current;
    const end = value;
    const dur = 400;
    const t0 = performance.now();

    const step = (t) => {
      const p = Math.min((t - t0) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(Math.round(start + (end - start) * eased));
      if (p < 1) requestAnimationFrame(step);
    };

    requestAnimationFrame(step);
    prev.current = value;
  }, [value]);

  return <>{display}</>;
}

export default function App() {
  const [count, setCount] = useState(0);
  const [activeIds, setActiveIds] = useState([]);
  const [status, setStatus] = useState("Disconnected");
  const [fps, setFps] = useState(0);
  const [error, setError] = useState(null);
  const [started, setStarted] = useState(false);
  const [fpsLimit, setFpsLimit] = useState(10);
  const [entry, setEntry] = useState(0);
  const [exit, setExit] = useState(0);
  const [rtspUrl, setRtspUrl] = useState("");
  const [useRtsp, setUseRtsp] = useState(false);
  const [frameSrc, setFrameSrc] = useState("");

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const frameImgRef = useRef(null);
  const wsRef = useRef(null);
  const streamRef = useRef(null);
  const sendLoopRef = useRef(null);
  const lastMsgTs = useRef(null);
  const startedRef = useRef(false);

  const memoizedIds = useMemo(() => activeIds.join(", "), [activeIds]);

  useEffect(() => { startedRef.current = started; }, [started]);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
    } catch (err) {
      setError("Camera access denied");
      console.log(err)
    }
  };

  const connectWebSocket = () => {
    if (wsRef.current) return;
    const endpoint = useRtsp
      ? "ws://localhost:8000/ws/rtsp-stream"
      : "ws://localhost:8000/ws/start-stream";
    const ws = new WebSocket(endpoint);
    wsRef.current = ws;

    ws.onopen = () => {
      setStatus("Connected");
      if (useRtsp && rtspUrl) ws.send(JSON.stringify({ rtsp_url: rtspUrl }));
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setEntry(data.entry_count);
      setExit(data.exit_count);
      setCount(data.total_count);
      setActiveIds(data.active_ids || []);

      if (data.frame) {
        const src = `data:image/jpeg;base64,${data.frame}`;
        setFrameSrc(src);
        if (frameImgRef.current) frameImgRef.current.src = src;
      }

      const now = performance.now();
      const delta = (now - lastMsgTs.current) / 1000;
      if (delta > 0) setFps(Math.min(60, Math.round(1 / delta)));
      lastMsgTs.current = now;
    };

    ws.onclose = () => {
      setStatus("Disconnected");
      wsRef.current = null;
      if (startedRef.current) setTimeout(connectWebSocket, 1500);
    };
  };

  const sendFrames = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");

    const send = () => {
      if (!startedRef.current) return;
      if (video.readyState === 4 && wsRef.current?.readyState === 1) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const base64 = canvas.toDataURL("image/jpeg", 0.5).split(",")[1];
        wsRef.current.send(JSON.stringify({ frame: base64 }));
      }
      sendLoopRef.current = setTimeout(send, 1000 / fpsLimit);
    };
    send();
  };

  const handleStart = async () => {
    if (started) return;
    setStarted(true);
    setError(null);
    if (!useRtsp) await startCamera();
    connectWebSocket();
    if (!useRtsp) setTimeout(sendFrames, 500);
  };

  const handleStop = () => {
    setStarted(false);
    if (sendLoopRef.current) clearTimeout(sendLoopRef.current);
    if (wsRef.current) wsRef.current.close();
    if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
    setFrameSrc("");
    setStatus("Stopped");
  };

  return (
    <div className="app">
      <header className="topbar">
        <h1>Vision Tracker</h1>
        <div className={`status ${status.toLowerCase()}`}>{status}</div>
      </header>

      <div className="dashboard">
        {/* LEFT — live feed */}
        <div className="left">
          <div className="video-card">
            <div className="video-header">
              <h3>Live Feed</h3>
              <span>{useRtsp ? "RTSP" : "Webcam"}</span>
            </div>
            <div className="video-wrapper">
              <img ref={frameImgRef} src={frameSrc} alt="stream" />
              {!started && <div className="overlay">Stream Offline</div>}
              {started && !frameSrc && <div className="overlay">Connecting...</div>}
            </div>
          </div>
        </div>

        {/* RIGHT — panels */}
        <div className="right">
          {/* Traffic */}
          <div className="card">
            <h4>Traffic</h4>
            <div className="stats">
              <div>
                <span>Entry</span>
                <h2><AnimatedNumber value={entry} /></h2>
              </div>
              <div>
                <span>Exit</span>
                <h2><AnimatedNumber value={exit} /></h2>
              </div>
              <div>
                <span>Total</span>
                <h2><AnimatedNumber value={count} /></h2>
              </div>
            </div>
          </div>

          {/* Performance */}
          <div className="card">
            <h4>Performance</h4>
            <p>FPS — {fps}</p>
            <p>Active IDs — {memoizedIds || "—"}</p>
          </div>

          {/* Controls */}
          <div className="card">
            <h4>Controls</h4>

            <div className="btn-group">
              <button onClick={handleStart} disabled={started}>Start</button>
              <button onClick={handleStop} disabled={!started}>Stop</button>
            </div>

            <div className="control">
              <label>Mode</label>
              <div className="toggle">
                <button className={!useRtsp ? "active" : ""} onClick={() => setUseRtsp(false)}>Cam</button>
                <button className={useRtsp ? "active" : ""} onClick={() => setUseRtsp(true)}>RTSP</button>
              </div>
            </div>

            <input
              type="text"
              placeholder="rtsp://..."
              value={rtspUrl}
              onChange={(e) => setRtspUrl(e.target.value)}
              disabled={started}
            />

            <div className="control">
              <label>FPS — {fpsLimit}</label>
              <input
                type="range"
                min="1"
                max="30"
                step="1"
                value={fpsLimit}
                onChange={(e) => setFpsLimit(Number(e.target.value))}
              />
            </div>
          </div>

          {error && <div className="error">{error}</div>}
        </div>
      </div>

      <video ref={videoRef} autoPlay playsInline hidden />
      <canvas ref={canvasRef} width={640} height={480} hidden />
    </div>
  );
}