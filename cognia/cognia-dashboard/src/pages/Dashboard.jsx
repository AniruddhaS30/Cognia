import { useEffect, useState } from "react";
import VoiceSession from "../components/VoiceSession";

const STATUS_CONFIG = {
    healthy: { label: "Healthy", color: "#22c55e", bg: "rgba(34,197,94,0.1)", border: "rgba(34,197,94,0.25)" },
    mild_concern: { label: "Mild Concern", color: "#eab308", bg: "rgba(234,179,8,0.1)", border: "rgba(234,179,8,0.25)" },
    moderate_concern: { label: "Moderate Concern", color: "#f97316", bg: "rgba(249,115,22,0.1)", border: "rgba(249,115,22,0.25)" },
    acute_concern: { label: "Acute Concern", color: "#ef4444", bg: "rgba(239,68,68,0.1)", border: "rgba(239,68,68,0.25)" },
    no_data: { label: "No Data", color: "#6b7280", bg: "rgba(107,114,128,0.1)", border: "rgba(107,114,128,0.25)" },
};

function MiniSparkline({ points, color }) {
    const scores = points.map(p => p.score);
    const min = Math.min(...scores), max = Math.max(...scores);
    const range = max - min || 1;
    const w = 300, h = 50;
    const path = points.map((p, i) => {
        const x = (i / (points.length - 1)) * w;
        const y = h - ((p.score - min) / range) * (h - 4) - 2;
        return `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    }).join(" ");
    const gradId = `g${color.replace("#", "")}`;
    return (
        <svg width="100%" viewBox={`0 0 ${w} ${h}`} style={{ overflow: "visible", display: "block" }}>
            <defs>
                <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={color} stopOpacity="0.25" />
                    <stop offset="100%" stopColor={color} stopOpacity="0" />
                </linearGradient>
            </defs>
            <path d={`${path} L ${w} ${h} L 0 ${h} Z`} fill={`url(#${gradId})`} />
            <path d={path} fill="none" stroke={color} strokeWidth="2"
                strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    );
}

export default function Dashboard({ patients, onSelectPatient, API }) {
    const [trends, setTrends] = useState({});
    const [activeSession, setActiveSession] = useState(null);

    useEffect(() => {
        patients.forEach(p => {
            fetch(`${API}/api/analysis/trend/${p.patient_id}`)
                .then(r => r.json())
                .then(data => setTrends(prev => ({ ...prev, [p.patient_id]: data })))
                .catch(() => { });
        });
    }, [patients]);

    const acuteCount = patients.filter(p => p.latest_status === "acute_concern").length;
    const totalSessions = patients.reduce((a, p) => a + p.session_count, 0);

    return (
        <div style={{ padding: "32px", maxWidth: 1200, margin: "0 auto" }}>
            <div style={{ marginBottom: 32 }}>
                <h1 style={{ color: "white", fontSize: 28, fontWeight: 700, letterSpacing: "-0.5px", margin: 0 }}>
                    Patient Overview
                </h1>
                <p style={{ color: "rgba(255,255,255,0.4)", fontSize: 14, margin: "6px 0 0 0" }}>
                    {patients.length} patients monitored · Click a patient to view full profile
                </p>
            </div>

            {/* Stats */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 16, marginBottom: 32 }}>
                {[
                    { label: "Total Patients", value: patients.length, icon: "👥", alert: false },
                    { label: "Acute Concern", value: acuteCount, icon: "🔴", alert: acuteCount > 0 },
                    { label: "Total Sessions", value: totalSessions, icon: "📊", alert: false },
                    { label: "Monitored Days", value: 30, icon: "📅", alert: false },
                ].map(s => (
                    <div key={s.label} style={{
                        background: s.alert ? "rgba(239,68,68,0.08)" : "rgba(255,255,255,0.03)",
                        border: `1px solid ${s.alert ? "rgba(239,68,68,0.25)" : "rgba(255,255,255,0.08)"}`,
                        borderRadius: 14, padding: "20px 24px",
                    }}>
                        <div style={{ fontSize: 24, marginBottom: 8 }}>{s.icon}</div>
                        <div style={{ fontSize: 32, fontWeight: 700, color: s.alert ? "#ef4444" : "white" }}>{s.value}</div>
                        <div style={{ color: "rgba(255,255,255,0.4)", fontSize: 13 }}>{s.label}</div>
                    </div>
                ))}
            </div>

            {/* Patient cards */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(340px,1fr))", gap: 20 }}>
                {patients.map(patient => {
                    const cfg = STATUS_CONFIG[patient.latest_status] || STATUS_CONFIG.no_data;
                    const trend = trends[patient.patient_id];
                    const points = trend?.data_points || [];
                    return (
                        <div key={patient.patient_id} onClick={() => onSelectPatient(patient)}
                            style={{
                                background: "rgba(255,255,255,0.03)", border: `1px solid ${cfg.border}`,
                                borderRadius: 18, padding: 24, cursor: "pointer", transition: "all 0.2s",
                            }}
                            onMouseEnter={e => e.currentTarget.style.background = "rgba(255,255,255,0.06)"}
                            onMouseLeave={e => e.currentTarget.style.background = "rgba(255,255,255,0.03)"}
                        >
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 20 }}>
                                <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                                    <div style={{
                                        width: 48, height: 48, borderRadius: 14, background: cfg.bg,
                                        border: `1px solid ${cfg.border}`, display: "flex",
                                        alignItems: "center", justifyContent: "center",
                                        fontSize: 20, fontWeight: 700, color: cfg.color,
                                    }}>{patient.name[0]}</div>
                                    <div>
                                        <div style={{ color: "white", fontWeight: 700, fontSize: 16 }}>{patient.name}</div>
                                        <div style={{ color: "rgba(255,255,255,0.4)", fontSize: 13 }}>
                                            Age {patient.age} · {patient.session_count} sessions
                                        </div>
                                    </div>
                                </div>
                                <div style={{
                                    background: cfg.bg, border: `1px solid ${cfg.border}`,
                                    color: cfg.color, fontSize: 11, fontWeight: 600,
                                    padding: "4px 10px", borderRadius: 20,
                                }}>{cfg.label}</div>
                            </div>

                            <div style={{ display: "flex", alignItems: "baseline", gap: 6, marginBottom: 16 }}>
                                <span style={{ fontSize: 42, fontWeight: 800, color: cfg.color, lineHeight: 1 }}>
                                    {patient.latest_score ?? "--"}
                                </span>
                                <span style={{ color: "rgba(255,255,255,0.3)", fontSize: 16 }}>/100</span>
                                <span style={{ marginLeft: "auto", color: "rgba(255,255,255,0.35)", fontSize: 12 }}>
                                    {trend?.trend_direction === "declining" ? "↘ Declining"
                                        : trend?.trend_direction === "improving" ? "↗ Improving"
                                            : trend?.trend_direction === "stable" ? "→ Stable" : ""}
                                </span>
                            </div>

                            {points.length > 0 && <div style={{ marginBottom: 16 }}><MiniSparkline points={points} color={cfg.color} /></div>}

                            <div style={{ display: "flex", justifyContent: "space-between", paddingTop: 16, borderTop: "1px solid rgba(255,255,255,0.06)" }}>
                                <span style={{ color: "rgba(255,255,255,0.3)", fontSize: 12 }}>
                                    30-day avg: {trend?.average_score ?? "--"}
                                </span>
                                <button
                                    onClick={e => { e.stopPropagation(); setActiveSession(p); }}
                                    style={{
                                        background: "linear-gradient(135deg, #1e3a5f, #2d5a8e)",
                                        color: "white", border: "none", padding: "8px 20px",
                                        borderRadius: 8, cursor: "pointer", fontSize: 13, fontWeight: 600,
                                    }}
                                >🎤 Start Session</button>
                                <span style={{ color: "#4f8ef7", fontSize: 12, fontWeight: 500 }}>View profile →</span>
                            </div>
                        </div>
                    );
                })}
            </div>
            {activeSession && (
                <VoiceSession
                    patient={activeSession}
                    API={API}
                    onClose={() => setActiveSession(null)}
                />
            )}
        </div>
    );
}
