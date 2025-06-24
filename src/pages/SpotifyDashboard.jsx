import React from "react";
import "../glow.css"; // For glow text
import "../orb.css";  // For orb backgrounds

export default function SpotifyDashboard() {
  return (
    <div style={{ position: "relative", zIndex: 0 }}>
      {/* Background Orbs */}
      <div className="orb purple" style={{ top: "10%", left: "5%" }}></div>
      <div className="orb blue" style={{ bottom: "10%", right: "10%" }}></div>
      <div className="orb green" style={{ top: "50%", right: "5%" }}></div>
      <div className="orb white" style={{ bottom: "20%", left: "15%" }}></div>

      {/* Dashboard UI */}
      <div
        style={{
          backgroundColor: "#0b1426",
          color: "white",
          minHeight: "100vh",
          padding: "40px",
          fontFamily: "'Manrope', 'Helvetica Neue', Helvetica, Arial, sans-serif",
          position: "relative",
          overflow: "hidden",
        }}
      >
        <h1
          className="glow-title"
          style={{
            fontSize: "2.5rem",
            fontWeight: 600,
            marginBottom: "32px",
            display: "flex",
            alignItems: "center",
            gap: "16px",
          }}
        >
          <img src="/spotify-logo.png" alt="Spotify Logo" style={{ height: "48px" }} />
          Spotify Dashboard
        </h1>

        {/* Profile & Now Playing */}
        <div style={{ display: "flex", gap: "32px", marginBottom: "48px" }}>
          <div
            style={{
              flex: 1,
              background: "#1c253b",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.3)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Profile</h3>
            <p style={{ marginBottom: "8px" }}><strong>Name:</strong> User Name</p>
            <p style={{ marginBottom: "8px" }}><strong>Email:</strong> user@email.com</p>
            <p style={{ marginBottom: "8px" }}><strong>Location:</strong> CA</p>
            <p><strong>Followers:</strong> 6</p>
          </div>

          <div
            style={{
              flex: 2,
              background: "#1c253b",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.3)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Now Playing</h3>
            <p style={{ marginBottom: "8px" }}><strong>Track:</strong> Track Name</p>
            <p style={{ marginBottom: "8px" }}><strong>Artist:</strong> Artist Name</p>
            <p><strong>Album:</strong> Dance Hits</p>
          </div>
        </div>

        {/* Analytics Section */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))",
            gap: "32px",
          }}
        >
          {/* Study Music Stats */}
          <div
            style={{
              background: "#1e2a45",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Study Music Stats</h3>
            <ul style={{ lineHeight: 1.75 }}>
              <li>Total playlist time</li>
              <li>Number of study playlists</li>
              <li>Instrumental track count</li>
            </ul>
          </div>

          {/* Your Playlists */}
          <div
            style={{
              background: "#1e2a45",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Your Playlists</h3>
            <ul style={{ lineHeight: 1.75 }}>
              <li>3 Ambient/Chill playlists</li>
              <li>Track counts and owner names</li>
            </ul>
          </div>

          {/* Listening Trends */}
          <div
            style={{
              background: "#1e2a45",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Listening Trends</h3>
            <ul style={{ lineHeight: 1.75 }}>
              <li>Study genre listening time</li>
              <li>Suggestions for improvement</li>
            </ul>
          </div>

          {/* Recommendations */}
          <div
            style={{
              background: "#1e2a45",
              padding: "24px",
              borderRadius: "20px",
              boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
            }}
          >
            <h3 style={{ fontSize: "1.25rem", fontWeight: 600, marginBottom: "16px" }}>Recommendations</h3>
            <ul style={{ lineHeight: 1.75 }}>
              <li>Instrumental/lo-fi/ambient track suggestions</li>
              <li>Curated study playlists with descriptions</li>
              <li>Radio stations: Lofi Radio, Ambient Radio</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
