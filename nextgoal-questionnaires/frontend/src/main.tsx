import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App, enforceHttps } from "./App";
import "./styles.css";

enforceHttps();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
