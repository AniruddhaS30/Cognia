import { useState, useRef, useEffect } from "react";

const STATUS_CONFIG = {
    healthy: { label: "Healthy", color: "#22c55e", bg: "rgba(34,197,94,0.1)" },
    mild_concern: { label: "Mild Concern", color: "#eab308", bg: "rgba(234,179,8,0.1)" },
    moderate_concern: { label: "Moderate Concern", color: "#f97316", bg: "rgba(249,115,22,0.1)" },
    acute_concern: { label: "Acute Concern", color: "#ef4444", bg: "rgba(239,68,68,0.1)" },
};

export default function VoiceSession({ patient, API, onClose }) {
    const [phase, setPhase] = useState("idle");
    const [sessionId, setSessionId] = useState(null);
    const [aiText, setAiText] = useState("Starting session...");
    const [score, setScore] = useState(null);
    const [status, setStatus] = useState(null);
    const [markers, setMarkers] = useState([]);
    const [alertFired, setAlertFired] = useState(false);
    const [history, setHistory] = useState([]);

    const mediaRecorderRef = useRef(null);
    const audioChunksRef = useRef([]);
    const streamRef = useRef(null);
    const audioRef = useRef(new Audio());

    useEffect(() => { startSession(); }, []);

    const startSession = async () => {
        setPhase("starting");
        try {
            const res = await fetch(`${API}/api/sessions/start-with-audio?patient_id=${patient.patient_id}`, { method: "POST" });
            const data = await res.json();
            setSessionId(data.session_id);
            setAiText(data.opening_text);
            setHistory([{ role: "cognia", text: data.opening_text }]);
            setPhase("ai_speaking");
            await playAudio(data.opening_audio);
            setPhase("listening");
        } catch {
            setAiText("Could not connect to backend.");
            setPhase("listening");
        }
    };

    const playAudio = (b64) => new Promise((resolve) => {
        if (!b64) { resolve(); return; }
        try {
            const bytes = atob(b64);
            const arr = new Uint8Array(bytes.length);
            for (let i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
            const blob = new Blob([arr], { type: "audio/mp3" });
            const url = URL.createObjectURL(blob);
            audioRef.current.src = url;
            audioRef.current.onended = () => { URL.revokeObjectURL(url); resolve(); };
            audioRef.current.onerror = resolve;
            audioRef.current.play().catch(resolve);
        } catch { resolve(); }
    });

    const startRecording = async () => {
        if (phase !== "listening") return;
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            streamRef.current = stream;
            audioChunksRef.current = [];
            const mr = new MediaRecorder(stream, { mimeType: "audio/webm" });
            mr.ondataavailable = e => { if (e.data.size > 0) audioChunksRef.current.push(e.data); };
            mr.start(100);
            mediaRecorderRef.current = mr;
            setPhase("recording");
        } catch {
            alert("Microphone access denied. Please allow mic access in browser settings.");
        }
    };

    const stopRecording = async () => {
        if (phase !== "recording") return;
        setPhase("processing");
        mediaRecorderRef.current?.stop();
        streamRef.current?.getTracks().forEach(t => t.stop());
        await new Promise(r => setTimeout(r, 400));

        const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        const formData = new FormData();
        formData.append("audio", blob, "recording.webm");

        try {
            const res = await fetch(`${API}/api/sessions/${sessionId}/voice-turn`, { method: "POST", body: formData });
            const data = await res.json();
            setAiText(data.ai_response);
            setScore(data.overall_score);
            setStatus(data.status);
            setMarkers(data.markers || []);
            setAlertFired(data.alert_triggered);
            setHistory(h => [
                ...h,
                { role: "patient", text: data.transcript },
                { role: "cognia", text: data.ai_response },
            ]);
            setPhase("ai_speaking");
            await playAudio(data.audio_b64);
            setPhase("listening");
        } catch {
            setAiText("Error processing audio. Please try again.");
            setPhase("listening");
        }
    };

    const cfg = STATUS_CONFIG[status] || { label: "", color: "#6b7280", bg: "transparent" };
    const isRec = phase === "recording";

    return (
        <div style={{
            position: "fixed", inset: 0, background: "rgba(0,0,0,0.85)",
            backdropFilter: "blur(8px)", zIndex: 1000,
            display: "flex", alignItems: "center", justifyContent: "center", padding: 20,
        }}>
            <div style={{
                background: "#0f1729", border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 24, width: "100%", maxWidth: 700,
                maxHeight: "90vh", overflowY: "auto", padding: 32,
            }}>
                {/* Header */}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
                    <div>
                        <h2 style={{ color: "white", margin: 0, fontSize: 20, fontWeight: 700 }}>
                            Session — {patient.name}
                        </h2>
                        <p style={{ color: "rgba(255,255,255,0.4)", margin: "4px 0 0 0", fontSize: 13 }}>
                            Age {patient.age} · Cognitive check-in
                        </p>
                    </div>
                    <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                        {score !== null && (
                            <div style={{
                                background: cfg.bg, border: `1px solid ${cfg.color}40`,
                                color: cfg.color, padding: "6px 16px", borderRadius: 20,
                                fontWeight: 700, fontSize: 15,
                            }}>
                                {score.toFixed(0)}/100 · {cfg.label}
                            </div>
                        )}
                        {phase !== "ended" && (
                            <button onClick={() => setPhase("ended")} style={{
                                background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
                                color: "#ef4444", padding: "8px 16px", borderRadius: 10,
                                cursor: "pointer", fontSize: 13, fontWeight: 600,
                            }}>End Session</button>
                        )}
                        <button onClick={onClose} style={{
                            background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.1)",
                            color: "rgba(255,255,255,0.6)", padding: "8px 16px", borderRadius: 10,
                            cursor: "pointer", fontSize: 13,
                        }}>✕</button>
                    </div>
                </div>

                {/* Conversation history */}
                <div style={{
                    background: "rgba(0,0,0,0.3)", borderRadius: 16, padding: 20,
                    minHeight: 160, maxHeight: 240, overflowY: "auto", marginBottom: 24,
                }}>
                    {history.map((msg, i) => (
                        <div key={i} style={{
                            display: "flex",
                            justifyContent: msg.role === "cognia" ? "flex-start" : "flex-end",
                            marginBottom: 12,
                        }}>
                            <div style={{
                                maxWidth: "75%", padding: "10px 16px", borderRadius: 14,
                                background: msg.role === "cognia"
                                    ? "linear-gradient(135deg, #1e3a5f, #2d5a8e)"
                                    : "rgba(255,255,255,0.08)",
                                color: "white", fontSize: 14, lineHeight: 1.6,
                            }}>
                                {msg.role === "cognia" && (
                                    <div style={{ color: "rgba(255,255,255,0.5)", fontSize: 11, marginBottom: 4 }}>🧠 Cognia</div>
                                )}
                                {msg.text}
                            </div>
                        </div>
                    ))}
                    {phase === "processing" && (
                        <div style={{ color: "rgba(255,255,255,0.3)", fontSize: 13, textAlign: "center", padding: 12 }}>
                            Analysing response...
                        </div>
                    )}
                </div>

                {/* Alert banner */}
                {alertFired && (
                    <div style={{
                        background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
                        borderRadius: 12, padding: 14, marginBottom: 20,
                        color: "#ef4444", fontSize: 13, fontWeight: 600,
                    }}>
                        🔴 Alert sent to family — acute concern detected
                    </div>
                )}

                {/* Mic button */}
                {phase === "ended" ? (
                    <div style={{ textAlign: "center", padding: "20px 0" }}>
                        <div style={{ fontSize: 48, marginBottom: 12 }}>✅</div>
                        <div style={{ color: "white", fontSize: 18, fontWeight: 700 }}>Session Complete</div>
                        <div style={{ color: "rgba(255,255,255,0.4)", fontSize: 14, marginTop: 6 }}>
                            Scores saved · Dashboard updated
                        </div>
                        <button onClick={onClose} style={{
                            marginTop: 20, background: "linear-gradient(135deg, #1e3a5f, #2d5a8e)",
                            color: "white", border: "none", padding: "12px 32px",
                            borderRadius: 12, cursor: "pointer", fontSize: 14, fontWeight: 600,
                        }}>Back to Dashboard</button>
                    </div>
                ) : (
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
                        <button
                            onMouseDown={startRecording}
                            onMouseUp={stopRecording}
                            onTouchStart={e => { e.preventDefault(); startRecording(); }}
                            onTouchEnd={e => { e.preventDefault(); stopRecording(); }}
                            disabled={phase !== "listening" && phase !== "recording"}
                            style={{
                                width: 80, height: 80, borderRadius: "50%", border: "none",
                                cursor: phase === "listening" || phase === "recording" ? "pointer" : "not-allowed",
                                background: isRec
                                    ? "linear-gradient(135deg, #ef4444, #dc2626)"
                                    : phase === "processing" || phase === "starting"
                                        ? "linear-gradient(135deg, #6b7280, #4b5563)"
                                        : phase === "ai_speaking"
                                            ? "linear-gradient(135deg, #4f8ef7, #6366f1)"
                                            : "linear-gradient(135deg, #1e3a5f, #2d5a8e)",
                                boxShadow: isRec ? "0 0 30px rgba(239,68,68,0.6)" : "0 0 20px rgba(30,58,95,0.5)",
                                fontSize: 28, transition: "all 0.2s",
                                transform: isRec ? "scale(1.1)" : "scale(1)",
                            }}
                        >
                            {phase === "processing" || phase === "starting" ? "⏳"
                                : phase === "ai_speaking" ? "🔊"
                                    : isRec ? "⏹"
                                        : "🎤"}
                        </button>
                        <p style={{ color: "rgba(255,255,255,0.5)", fontSize: 14, margin: 0 }}>
                            {phase === "recording" ? "Recording... Release to send"
                                : phase === "processing" ? "Analysing your response..."
                                    : phase === "ai_speaking" ? "Cognia is speaking..."
                                        : phase === "starting" ? "Starting session..."
                                            : "Hold to speak · Release to send"}
                        </p>
                    </div>
                )}

                {/* Live markers grid */}
                {markers.length > 0 && (
                    <div style={{ marginTop: 28 }}>
                        <h4 style={{ color: "white", margin: "0 0 14px 0", fontSize: 14, fontWeight: 600 }}>
                            Live Cognitive Markers
                        </h4>
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                            {markers.map(m => {
                                const c = m.score >= 80 ? "#22c55e" : m.score >= 60 ? "#eab308" : m.score >= 40 ? "#f97316" : "#ef4444";
                                return (
                                    <div key={m.key} style={{
                                        background: "rgba(255,255,255,0.03)", borderRadius: 10, padding: "10px 14px",
                                        border: "1px solid rgba(255,255,255,0.06)",
                                    }}>
                                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                                            <span style={{ color: "rgba(255,255,255,0.5)", fontSize: 11 }}>{m.name}</span>
                                            <span style={{ color: c, fontSize: 12, fontWeight: 700 }}>{m.score?.toFixed(0)}</span>
                                        </div>
                                        <div style={{ background: "rgba(255,255,255,0.06)", borderRadius: 3, height: 4 }}>
                                            <div style={{ width: `${m.score}%`, height: "100%", borderRadius: 3, background: c }} />
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
