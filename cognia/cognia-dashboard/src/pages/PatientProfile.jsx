import { useEffect, useState } from "react";
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid,
    Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";

const STATUS_CONFIG = {
    healthy: { label: "Healthy", color: "#22c55e", bg: "rgba(34,197,94,0.1)", border: "rgba(34,197,94,0.25)" },
    mild_concern: { label: "Mild Concern", color: "#eab308", bg: "rgba(234,179,8,0.1)", border: "rgba(234,179,8,0.25)" },
    moderate_concern: { label: "Moderate Concern", color: "#f97316", bg: "rgba(249,115,22,0.1)", border: "rgba(249,115,22,0.25)" },
    acute_concern: { label: "Acute Concern", color: "#ef4444", bg: "rgba(239,68,68,0.1)", border: "rgba(239,68,68,0.25)" },
};

function CustomDot({ cx, cy, payload }) {
    const cfg = STATUS_CONFIG[payload.status] || { color: "#6b7280" };
    return <circle cx={cx} cy={cy} r={4} fill={cfg.color} stroke="#0a0f1e" strokeWidth={2} />;
}

function CustomTooltip({ active, payload }) {
    if (!active || !payload?.length) return null;
    const d = payload[0].payload;
    const cfg = STATUS_CONFIG[d.status] || { label: d.status, color: "#6b7280" };
    return (
        <div style={{
            background: "#0f1729", border: `1px solid ${cfg.color}40`,
            borderRadius: 10, padding: "10px 14px", fontSize: 13,
        }}>
            <div style={{ color: "rgba(255,255,255,0.5)", marginBottom: 4 }}>{d.date} · Day {d.day}</div>
            <div style={{ color: cfg.color, fontWeight: 700, fontSize: 18 }}>{d.score} <span style={{ fontSize: 12, fontWeight: 400 }}>/100</span></div>
            <div style={{ color: cfg.color, fontSize: 11 }}>{cfg.label}</div>
        </div>
    );
}

export default function PatientProfile({ patient, API, onBack }) {
    const [trend, setTrend] = useState(null);
    const [markers, setMarkers] = useState(null);
    const [selectedSession, setSelectedSession] = useState(null);
    const [sessionDetail, setSessionDetail] = useState(null);

    useEffect(() => {
        fetch(`${API}/api/analysis/trend/${patient.patient_id}`)
            .then(r => r.json()).then(setTrend).catch(() => { });
        fetch(`${API}/api/analysis/markers/${patient.patient_id}`)
            .then(r => r.json()).then(setMarkers).catch(() => { });
    }, [patient]);

    const loadSession = (sessionId) => {
        setSelectedSession(sessionId);
        fetch(`${API}/api/analysis/session/${sessionId}`)
            .then(r => r.json()).then(setSessionDetail).catch(() => { });
    };

    const cfg = STATUS_CONFIG[patient.latest_status] || STATUS_CONFIG.healthy;

    return (
        <div style={{ padding: "32px", maxWidth: 1200, margin: "0 auto" }}>
            {/* Back */}
            <button onClick={onBack} style={{
                background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.1)",
                color: "rgba(255,255,255,0.6)", padding: "8px 16px", borderRadius: 8,
                cursor: "pointer", fontSize: 13, marginBottom: 24, display: "flex",
                alignItems: "center", gap: 6,
            }}>← Back to Overview</button>

            {/* Patient header */}
            <div style={{
                background: "rgba(255,255,255,0.03)", border: `1px solid ${cfg.border}`,
                borderRadius: 18, padding: 28, marginBottom: 24,
                display: "flex", justifyContent: "space-between", alignItems: "center",
            }}>
                <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
                    <div style={{
                        width: 64, height: 64, borderRadius: 18, background: cfg.bg,
                        border: `1px solid ${cfg.border}`, display: "flex",
                        alignItems: "center", justifyContent: "center",
                        fontSize: 28, fontWeight: 800, color: cfg.color,
                    }}>{patient.name[0]}</div>
                    <div>
                        <h2 style={{ color: "white", margin: 0, fontSize: 24, fontWeight: 700 }}>{patient.name}</h2>
                        <p style={{ color: "rgba(255,255,255,0.4)", margin: "4px 0 0 0", fontSize: 14 }}>
                            Age {patient.age} · {patient.session_count} sessions recorded
                        </p>
                    </div>
                </div>
                <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 52, fontWeight: 800, color: cfg.color, lineHeight: 1 }}>
                        {patient.latest_score}
                    </div>
                    <div style={{
                        background: cfg.bg, border: `1px solid ${cfg.border}`,
                        color: cfg.color, fontSize: 12, fontWeight: 600,
                        padding: "4px 12px", borderRadius: 20, display: "inline-block", marginTop: 6,
                    }}>{cfg.label}</div>
                </div>
            </div>

            {/* Trend chart */}
            <div style={{
                background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
                borderRadius: 18, padding: 28, marginBottom: 24,
            }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
                    <div>
                        <h3 style={{ color: "white", margin: 0, fontSize: 18, fontWeight: 600 }}>30-Day Cognitive Trend</h3>
                        <p style={{ color: "rgba(255,255,255,0.4)", fontSize: 13, margin: "4px 0 0 0" }}>
                            Click any point to view that session's transcript and markers
                        </p>
                    </div>
                    <div style={{
                        background: trend?.trend_direction === "declining" ? "rgba(239,68,68,0.1)" : "rgba(34,197,94,0.1)",
                        border: `1px solid ${trend?.trend_direction === "declining" ? "rgba(239,68,68,0.3)" : "rgba(34,197,94,0.3)"}`,
                        color: trend?.trend_direction === "declining" ? "#ef4444" : "#22c55e",
                        padding: "6px 14px", borderRadius: 20, fontSize: 13, fontWeight: 600,
                    }}>
                        {trend?.trend_direction === "declining" ? "↘ Declining"
                            : trend?.trend_direction === "improving" ? "↗ Improving" : "→ Stable"}
                    </div>
                </div>

                {trend?.data_points && (
                    <ResponsiveContainer width="100%" height={280}>
                        <LineChart data={trend.data_points} onClick={e => e?.activePayload && loadSession(e.activePayload[0].payload.session_id)}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                            <XAxis dataKey="date" tick={{ fill: "rgba(255,255,255,0.3)", fontSize: 11 }}
                                tickLine={false} axisLine={false} interval={4} />
                            <YAxis domain={[0, 100]} tick={{ fill: "rgba(255,255,255,0.3)", fontSize: 11 }}
                                tickLine={false} axisLine={false} />
                            <Tooltip content={<CustomTooltip />} />
                            <ReferenceLine y={80} stroke="rgba(34,197,94,0.3)" strokeDasharray="4 4" label={{ value: "Healthy", fill: "#22c55e", fontSize: 10 }} />
                            <ReferenceLine y={60} stroke="rgba(234,179,8,0.3)" strokeDasharray="4 4" label={{ value: "Mild", fill: "#eab308", fontSize: 10 }} />
                            <ReferenceLine y={40} stroke="rgba(249,115,22,0.3)" strokeDasharray="4 4" label={{ value: "Moderate", fill: "#f97316", fontSize: 10 }} />
                            <Line type="monotone" dataKey="score" stroke="#4f8ef7" strokeWidth={2.5}
                                dot={<CustomDot />} activeDot={{ r: 7, fill: "#4f8ef7" }} />
                        </LineChart>
                    </ResponsiveContainer>
                )}

                {/* Week labels */}
                <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
                    {["Week 1 🟢", "Week 2 🟡", "Week 3 🟠", "Week 4 🔴"].map((w, i) => (
                        <div key={i} style={{
                            flex: 1, textAlign: "center", padding: "6px 0",
                            background: "rgba(255,255,255,0.03)", borderRadius: 8,
                            color: "rgba(255,255,255,0.4)", fontSize: 12,
                        }}>{w}</div>
                    ))}
                </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
                {/* Marker breakdown */}
                <div style={{
                    background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
                    borderRadius: 18, padding: 24,
                }}>
                    <h3 style={{ color: "white", margin: "0 0 20px 0", fontSize: 16, fontWeight: 600 }}>
                        Cognitive Marker Breakdown
                    </h3>
                    {markers?.breakdown && Object.entries(markers.breakdown).map(([key, m]) => {
                        const score = m.avg_score;
                        const color = score >= 80 ? "#22c55e" : score >= 60 ? "#eab308" : score >= 40 ? "#f97316" : "#ef4444";
                        return (
                            <div key={key} style={{ marginBottom: 14 }}>
                                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                                    <span style={{ color: "rgba(255,255,255,0.7)", fontSize: 13 }}>{m.marker_name}</span>
                                    <span style={{ color, fontSize: 13, fontWeight: 600 }}>{score}</span>
                                </div>
                                <div style={{ background: "rgba(255,255,255,0.06)", borderRadius: 4, height: 6 }}>
                                    <div style={{
                                        width: `${score}%`, height: "100%", borderRadius: 4,
                                        background: color, transition: "width 0.8s ease",
                                    }} />
                                </div>
                            </div>
                        );
                    })}
                </div>

                {/* Session detail */}
                <div style={{
                    background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
                    borderRadius: 18, padding: 24,
                }}>
                    <h3 style={{ color: "white", margin: "0 0 20px 0", fontSize: 16, fontWeight: 600 }}>
                        {sessionDetail ? `Session — ${sessionDetail.date?.slice(0, 10)}` : "Session Detail"}
                    </h3>
                    {!sessionDetail ? (
                        <div style={{
                            height: 200, display: "flex", alignItems: "center", justifyContent: "center",
                            color: "rgba(255,255,255,0.2)", fontSize: 14, flexDirection: "column", gap: 8,
                        }}>
                            <span style={{ fontSize: 32 }}>👆</span>
                            Click any point on the chart to view that session
                        </div>
                    ) : (
                        <div>
                            <div style={{ marginBottom: 16 }}>
                                <div style={{
                                    background: "rgba(255,255,255,0.04)", borderRadius: 10,
                                    padding: 14, fontSize: 14, color: "rgba(255,255,255,0.7)",
                                    lineHeight: 1.6, maxHeight: 120, overflowY: "auto",
                                    borderLeft: `3px solid ${STATUS_CONFIG[sessionDetail.status]?.color || "#6b7280"}`,
                                }}>
                                    {sessionDetail.transcript || "No transcript available"}
                                </div>
                            </div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                {sessionDetail.markers?.slice(0, 6).map(m => (
                                    <div key={m.key} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                        <span style={{ color: "rgba(255,255,255,0.5)", fontSize: 12, flex: 1 }}>{m.name}</span>
                                        <div style={{ width: 80, background: "rgba(255,255,255,0.06)", borderRadius: 3, height: 4 }}>
                                            <div style={{ width: `${m.score}%`, height: "100%", borderRadius: 3, background: m.color }} />
                                        </div>
                                        <span style={{ color: m.color, fontSize: 12, fontWeight: 600, width: 28, textAlign: "right" }}>
                                            {m.score}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* PDF download */}
            <div style={{ marginTop: 24, textAlign: "center" }}>
                <a href={`${API}/api/reports/patients/${patient.patient_id}/pdf`} target="_blank" rel="noreferrer"
                    style={{
                        display: "inline-flex", alignItems: "center", gap: 8,
                        background: "linear-gradient(135deg, #1e3a5f, #2d5a8e)",
                        color: "white", padding: "12px 28px", borderRadius: 10,
                        textDecoration: "none", fontWeight: 600, fontSize: 14,
                        border: "1px solid rgba(79,142,247,0.3)",
                    }}>
                    📄 Download Clinical PDF Report
                </a>
                <p style={{ color: "rgba(255,255,255,0.3)", fontSize: 12, marginTop: 8 }}>
                    For doctor visits — includes full 30-day history and marker analysis
                </p>
            </div>
        </div>
    );
}
