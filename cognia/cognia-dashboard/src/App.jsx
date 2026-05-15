import { useState, useEffect } from "react";
import Dashboard from "./pages/Dashboard";
import PatientProfile from "./pages/PatientProfile";
import AlertCenter from "./pages/AlertCenter";

const API = "https://cognia-8r6y.onrender.com";

export default function App() {
    const [page, setPage] = useState("dashboard");
    const [selectedPatient, setSelectedPatient] = useState(null);
    const [patients, setPatients] = useState([]);

    useEffect(() => {
        fetch(`${API}/api/analysis/all-patients`)
            .then(r => r.json())
            .then(setPatients)
            .catch(() => { });
    }, []);

    const goToProfile = (patient) => {
        setSelectedPatient(patient);
        setPage("profile");
    };

    return (
        <div style={{ minHeight: "100vh", background: "#0a0f1e", fontFamily: "'DM Sans', sans-serif" }}>
            {/* Top Nav */}
            <nav style={{
                background: "rgba(255,255,255,0.03)",
                borderBottom: "1px solid rgba(255,255,255,0.08)",
                padding: "0 32px",
                display: "flex", alignItems: "center", gap: 32, height: 60,
                position: "sticky", top: 0, zIndex: 100,
                backdropFilter: "blur(12px)",
            }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <div style={{
                        width: 32, height: 32, borderRadius: 8,
                        background: "linear-gradient(135deg, #4f8ef7, #a78bfa)",
                        display: "flex", alignItems: "center", justifyContent: "center",
                        fontSize: 16,
                    }}>🧠</div>
                    <span style={{ color: "white", fontWeight: 700, fontSize: 18, letterSpacing: "-0.5px" }}>
                        Cognia
                    </span>
                    <span style={{
                        background: "rgba(79,142,247,0.15)", color: "#4f8ef7",
                        fontSize: 10, fontWeight: 600, padding: "2px 8px",
                        borderRadius: 20, border: "1px solid rgba(79,142,247,0.3)",
                        letterSpacing: "0.5px",
                    }}>FAMILY DASHBOARD</span>
                </div>

                <div style={{ display: "flex", gap: 4, marginLeft: 16 }}>
                    {[
                        { id: "dashboard", label: "Overview" },
                        { id: "alerts", label: "Alerts" },
                    ].map(item => (
                        <button key={item.id} onClick={() => setPage(item.id)} style={{
                            background: page === item.id ? "rgba(79,142,247,0.15)" : "transparent",
                            color: page === item.id ? "#4f8ef7" : "rgba(255,255,255,0.5)",
                            border: page === item.id ? "1px solid rgba(79,142,247,0.3)" : "1px solid transparent",
                            padding: "6px 16px", borderRadius: 8, cursor: "pointer",
                            fontSize: 13, fontWeight: 500, transition: "all 0.2s",
                        }}>{item.label}</button>
                    ))}
                </div>

                <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 8 }}>
                    <div style={{
                        width: 8, height: 8, borderRadius: "50%",
                        background: "#22c55e", boxShadow: "0 0 8px #22c55e",
                    }} />
                    <span style={{ color: "rgba(255,255,255,0.4)", fontSize: 12 }}>Live monitoring</span>
                </div>
            </nav>

            {/* Pages */}
            {page === "dashboard" && (
                <Dashboard patients={patients} onSelectPatient={goToProfile} API={API} />
            )}
            {page === "profile" && selectedPatient && (
                <PatientProfile patient={selectedPatient} API={API} onBack={() => setPage("dashboard")} />
            )}
            {page === "alerts" && (
                <AlertCenter patients={patients} API={API} />
            )}
        </div>
    );
}

