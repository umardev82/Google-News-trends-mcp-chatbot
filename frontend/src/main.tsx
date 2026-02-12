/**
 * =============================================================================
 * Application Entry Point — React DOM render
 * =============================================================================
 *
 * Renders the App component into the DOM element with id="root".
 * Uses React 18's createRoot API for concurrent rendering.
 *
 * StrictMode is enabled to highlight potential problems during development.
 * =============================================================================
 */

import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

// Render the application into the root DOM element
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
