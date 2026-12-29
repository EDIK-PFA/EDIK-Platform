import { createRoot } from "react-dom/client";
import Keycloak from "keycloak-js";
import App from "./App";

const root = createRoot(document.getElementById("root")!);
const auth = new Keycloak({url: "http://localhost:9090", realm: "edik", clientId: "edik-web"});
root.render(<p>Connecting to EDIK…</p>);
auth.init({onLoad: "login-required", pkceMethod: "S256", checkLoginIframe: false})
  .then(ok => { if (ok) root.render(<App auth={auth} />); })
  .catch(() => root.render(<p>Sign-in failed. Check Keycloak on port 9090 and reload.</p>));
