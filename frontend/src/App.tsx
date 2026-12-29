import {useEffect, useState} from "react";
import type Keycloak from "keycloak-js";
import "./style.css";

type DocumentRow = {id:string, title:string, status:string, error?:string};
type Result = {answer?:string, mode:string, model?:string, sources:{title:string, page:number, content:string}[]};

export default function App({auth}: {auth:Keycloak}) {
  const [docs, setDocs] = useState<DocumentRow[]>([]);
  const [result, setResult] = useState<Result>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [offline, setOffline] = useState(false);

  async function api(path:string, init:RequestInit = {}) {
    await auth.updateToken(30);
    const headers = new Headers(init.headers);
    headers.set("Authorization", "Bearer " + auth.token);
    const res = await fetch("http://localhost:8080/api/" + path, {...init, headers});
    if (res.status === 401) await auth.login();
    if (!res.ok) throw Error("Request failed (" + res.status + ")");
    return res.json();
  }

  async function refresh() {
    try { setDocs(await api("documents")); setOffline(false); }
    catch { setOffline(true); }
  }

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 4000);
    return () => clearInterval(timer);
  }, []);

  async function submit(form:HTMLFormElement, upload:boolean) {
    const data = new FormData(form);
    setError(""); setBusy(true);
    try {
      if (upload) {
        await api("documents", {method:"POST", body:data});
        form.reset();
        await refresh();
      } else {
        setResult(undefined);
        setResult(await api("chat", {method:"POST", headers:{"Content-Type":"application/json"},
          body:JSON.stringify({question:data.get("question")})}));
      }
    } catch (e) { setError(String(e)); }
    finally { setBusy(false); }
  }

  return <main>
    <header><strong>EDIK / Library</strong><button onClick={() => auth.logout()}>Sign out</button></header>
    <h1>Ask your documents</h1>
    <p>Search the indexed pages of your private PDF collection.</p>
    {offline && <p role="alert">Library unavailable. Retrying…</p>}
    {error && <p role="alert">{error}</p>}
    <section>
      <form onSubmit={e => {e.preventDefault(); submit(e.currentTarget,false)}}>
        <input aria-label="Question" name="question" required maxLength={1000} placeholder="What would you like to know?"/>
        <button disabled={busy || !docs.some(d => d.status==="READY")}>Ask</button>
      </form>
      {busy && <p role="status">Working…</p>}
      {result && <><p>{result.answer || (result.sources.length ? "Matching passages" : "No matching passages.")}</p>
        {result.answer && <small>Answered by {result.model}{result.mode==="fallback" && " (backup model)"}</small>}
        {result.mode==="unavailable" && <p role="status">The language models are unavailable. Showing the matching passages only.</p>}
        {result.sources.map((s,i) => <article key={i}><strong>[{i+1}] {s.title} · p. {s.page}</strong><p>{s.content}</p></article>)}</>}
    </section>
    <h2>My documents</h2>
    <form onSubmit={e => {e.preventDefault(); submit(e.currentTarget,true)}}>
      <input aria-label="PDF file" type="file" name="file" accept=".pdf" required/>
      <button disabled={busy}>Upload PDF</button>
    </form>
    {!docs.length && <p>Upload a text-based PDF up to 50 MB to get started.</p>}
    {docs.map(d => <article key={d.id}>{d.title} <small>{d.status} {d.error}</small></article>)}
  </main>;
}
