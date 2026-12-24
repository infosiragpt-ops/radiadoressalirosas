import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App.jsx";
import { installSound } from "./sonido/sonido.js";
import "./styles.css";
import "./catalog.css";
import "./home.css";

installSound();

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
