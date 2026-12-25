import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useParams } from "react-router";
import { api, useMe, type Page } from "./api";
import { Chat } from "./Chat";
import { Consent } from "./Consent";
import { TABS, type Row, type TabName } from "./format";
import { Pager } from "./Pager";

function Table({ patientId, tab }: { patientId: string; tab: TabName }) {
  const [offset, setOffset] = useState(0);
  const { data, error } = useQuery({
    queryKey: ["record", patientId, tab, offset],
    // The live tab asks for new readings every 3 seconds.
    refetchInterval: tab === "live" ? 3000 : false,
    queryFn: () => api<Page<Row>>(`/patients/${patientId}/${tab}?limit=20&offset=${offset}`),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  return (
    <>
      <table>
        <thead>
          <tr>{TABS[tab].columns.map((c) => <th key={c}>{c}</th>)}</tr>
        </thead>
        <tbody>
          {data.items.map((row) => (
            <tr key={String(row.id)}>
              {TABS[tab].cells(row).map((cell, i) => <td key={i}>{cell}</td>)}
              {tab === "reports" && (
                <td>
                  {row.has_pdf
                    ? <a href={`/api/v1/patients/${patientId}/reports/${row.id}/pdf`} download>Download</a>
                    : "-"}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      <Pager page={data} onChange={setOffset} />
    </>
  );
}

export function Record() {
  const patientId = useParams().patientId!;
  const [tab, setTab] = useState<TabName>("conditions");
  const { data: user } = useMe();

  return (
    <div className="columns">
      <section className="card">
        <h2>Patient {patientId}</h2>
        {user?.role === "patient" && <Consent patientId={patientId} />}
        <div className="row">
          {(Object.keys(TABS) as TabName[]).map((name) => (
            <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>
              {TABS[name].label}
            </button>
          ))}
        </div>
        {/* The key resets paging when the patient or tab changes. */}
        <Table key={`${patientId}-${tab}`} patientId={patientId} tab={tab} />
      </section>
      <Chat key={patientId} patientId={patientId} />
    </div>
  );
}
