// The browser only talks to the Gateway (rule 1).
export const API = "http://localhost:8080/api";

export default function App() {
  return (
    <main>
      <h1>EDIK</h1>
      <p>TODO: PDF upload, document list + status polling, chat with sources.</p>
    </main>
  );
}
