import { useEffect, useState } from "react";

const STATUS_CONFIG = {
    healthy: { label: "Healthy", color: "#22c55e" },
    mild_concern: { label: "Mild Concern", color: "#eab308" },
    moderate_concern: { label: "Moderate Concern", color: "#f97316" },
    acute_concern: { label: "Acute Concern", color: "#ef4444" },
};

export default function AlertCenter({ patients, API }) {
    const [summaries, setSummaries] = useState({});

    useEffect(() => {
        patients.forEach(p => {
            fetch(`${API}/api/reports/patients/${p.patient_id}/weekly`)
                .then(r => r.json())
                .then(data => setSummaries(prev => ({ ...prev, [p.patient_id]: data.summary })))
                .catch(() => { });
        });
    }, [patients]);

    const alertPatients = patients.filter(p => p.latest_status === "acute_concern");
    const warningPatients = patients.filter(p => p.latest_status === "moderate_concern");

    return (
        <div style={{ padding: "32px", maxWidth: 900, margin: "0 auto" }}>
            <div style={{ marginBottom: 32 }}>
                <h1 style={{ color: "white", fontSize: 28, fontWeight: 700, letterSpacing: "-0.5px", margin: 0 }}>
                    Alert Center
                </h1>
                <p style={{ color: "rgba(255,255,255,0.4)", fontSize: 14, margin: "6px 0 0 0" }}>
                    Patients requiring immediate or close attention
                </p>
            </div>

            {alertPatients.length === 0 && warningPatients.length === 0 && (
                <div style={{
                    background: "rgba(34,197,94,0.08)", border: "1px solid rgba(34,197,94,0.2)",
                    borderRadius: 16, padding: 32, textAlign: "center",
                }}>
                    <div style={{ fontSize: 40, marginBottom: 12 }}>✅</div>
                    <div style={{ color: "#22c55e", fontWeight: 600, fontSize: 18 }}>All patients are stable</div>
                    <div style={{ color: "rgba(255,255,255,0.4)", fontSize: 14, marginTop: 6 }}>
                        No immediate concerns detected across all monitored patients
                    </div>
                </div>
            )}

            {/* RED alerts */}
            {alertPatients.length > 0 && (
                <div style={{ marginBottom: 28 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
                        <div style={{ width: 10, height: 10, borderRadius: "50%", background: "#ef4444", boxShadow: "0 0 10px #ef4444" }} />
                        <h2 style={{ color: "#ef4444", margin: 0, fontSize: 16, fontWeight: 600 }}>
                            Immediate Attention Required ({alertPatients.length})
                        </h2>
                    </div>
                    {alertPatients.map(p => <AlertCard key={p.patient_id} patient={p} summary={summaries[p.patient_id]} API={API} />)}
                </div>
            )}

            {/* ORANGE warnings */}
            {warningPatients.length > 0 && (
                <div style={{ marginBottom: 28 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
                        <div style={{ width: 10, height: 10, borderRadius: "50%", background: "#f97316" }} />
                        <h2 style={{ color: "#f97316", margin: 0, fontSize: 16, fontWeight: 600 }}>
                            Monitor Closely ({warningPatients.length})
                        </h2>
                    </div>
                    {warningPatients.map(p => <AlertCard key={p.patient_id} patient={p} summary={summaries[p.patient_id]} API={API} />)}
                </div>
            )}

            {/* All patients weekly summary */}
            <div>
                <h2 style={{ color: "white", fontSize: 16, fontWeight: 600, marginBottom: 16 }}>Weekly Summary — All Patients</h2>
                {patients.map(p => {
                    const cfg = STATUS_CONFIG[p.latest_status] || { label: "Unknown", color: "#6b7280" };
                    return (
                        <div key={p.patient_id} style={{
                            background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
                            borderRadius: 14, padding: 20, marginBottom: 12,
                        }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                                    <div style={{
                                        width: 36, height: 36, borderRadius: 10,
                                        background: `${cfg.color}15`, border: `1px solid ${cfg.color}40`,
                                        display: "flex", alignItems: "center", justifyContent: "center",
                                        color: cfg.color, fontWeight: 700,
                                    }}>{p.name[0]}</div>
                                    <div>
                                        <div style={{ color: "white", fontWeight: 600 }}>{p.name}</div>
                                        <div style={{ color: cfg.color, fontSize: 12 }}>{cfg.label} · {p.latest_score}/100</div>
                                    </div>
                                </div>
                                <a href={`${API}/api/reports/patients/${p.patient_id}/pdf`} target="_blank" rel="noreferrer"
                                    style={{
                                        background: "rgba(79,142,247,0.1)", border: "1px solid rgba(79,142,247,0.25)",
                                        color: "#4f8ef7", padding: "6px 14px", borderRadius: 8,
                                        textDecoration: "none", fontSize: 12, fontWeight: 500,
                                    }}>📄 PDF</a>
                            </div>
                            {summaries[p.patient_id] && (
                                <p style={{
                                    color: "rgba(255,255,255,0.5)", fontSize: 13, margin: 0,
                                    lineHeight: 1.6, borderLeft: `2px solid ${cfg.color}40`, paddingLeft: 12,
                                }}>
                                    {summaries[p.patient_id]}
                                </p>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

function AlertCard({ patient, summary, API }) {
    const cfg = STATUS_CONFIG[patient.latest_status];
    return (
        <div style={{
            background: `${cfg.color}08`, border: `1px solid ${cfg.color}30`,
            borderRadius: 14, padding: 22, marginBottom: 12,
        }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <div>
                    <div style={{ color: "white", fontWeight: 700, fontSize: 18 }}>{patient.name}</div>
                    <div style={{ color: "rgba(255,255,255,0.4)", fontSize: 13 }}>
                        Age {patient.age} · Latest score: <span style={{ color: cfg.color, fontWeight: 600 }}>{patient.latest_score}/100</span>
                    </div>
                </div>
                <div style={{
                    background: `${cfg.color}15`, border: `1px solid ${cfg.color}40`,
                    color: cfg.color, padding: "6px 14px", borderRadius: 20,
                    fontSize: 12, fontWeight: 700,
                }}>{cfg.label}</div>
            </div>
            {summary && (
                <p style={{
                    color: "rgba(255,255,255,0.6)", fontSize: 13, margin: "14px 0 14px 0",
                    lineHeight: 1.7, background: "rgba(0,0,0,0.2)", padding: 14,
                    borderRadius: 8, borderLeft: `3px solid ${cfg.color}`,
                }}>{summary}</p>
            )}
            <div style={{ display: "flex", gap: 10 }}>
                <a href={`${API}/api/reports/patients/${patient.patient_id}/pdf`} target="_blank" rel="noreferrer"
                    style={{
                        background: "rgba(255,255,255,0.06)", border: "1px solid rgba(255,255,255,0.12)",
                        color: "white", padding: "8px 16px", borderRadius: 8,
                        textDecoration: "none", fontSize: 13, fontWeight: 500,
                    }}>📄 Download Clinical PDF</a>
            </div>
        </div>
    );
}
