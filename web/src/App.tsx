import { useEffect, useState, type ReactNode } from "react";
import SiteRow, { formatDate, formatTime, HISTORY_SIZE, toSlots, type Site } from "./SiteRow";

async function loadSites(): Promise<Site[]> {
  const response = await fetch("/status.json", { cache: "no-store" });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const data = await response.json();
  return data.sites;
}

// Drawn here rather than loaded from logo.svg, which follows the system theme for the favicon.
function Logo() {
  return (
    <svg className="logo" viewBox="5 5 22 22" aria-hidden="true">
      <path d="M25 16A9 9 0 1 1 16 7" />
      <circle cx="22.5" cy="9.5" r="2.7" />
    </svg>
  );
}

function Stats({ sites }: { sites: Site[] }) {
  const checks = sites.flatMap((site) => site.checks);
  const online = checks.filter((check) => check.up);
  const uptime = ((online.length / checks.length) * 100).toFixed(1);
  const average = Math.round(online.reduce((sum, check) => sum + check.ms!, 0) / online.length);
  const lastCheck = checks.map((check) => check.checkedAt).sort().at(-1)!;

  return (
    <dl>
      <div>
        <dd>{uptime}%</dd>
        <dt>uptime, last 30 checks</dt>
      </div>
      <div>
        <dd>{online.length > 0 ? `${average} ms` : "None"}</dd>
        <dt>average response</dt>
      </div>
      <div>
        <dd>{formatDate(lastCheck)}</dd>
        <dt>last check, {formatTime(lastCheck)}</dt>
      </div>
    </dl>
  );
}

function Page({ message, children }: { message?: string; children?: ReactNode }) {
  return (
    <main>
      <header>
        <h1>
          <Logo />
          Still Live
        </h1>
        {message && <p role="status">{message}</p>}
      </header>
      {children}
    </main>
  );
}

function Board({ sites }: { sites: Site[] }) {
  // The day under the pointer, as a column of the history. Null means the latest check.
  const [hovered, setHovered] = useState<number | null>(null);
  const column = hovered ?? HISTORY_SIZE - 1;

  const longest = sites.map((site) => site.checks).sort((a, b) => b.length - a.length)[0];
  const firstDate = longest[0].checkedAt;
  const lastDate = longest.at(-1)!.checkedAt;
  const hoveredDate = hovered === null ? null : toSlots(longest)[hovered]?.checkedAt;

  return (
    <Page>
      <Stats sites={sites} />
      <section className="board" onPointerLeave={() => setHovered(null)}>
        <p className="row axis">
          <span>
            <span>{formatDate(firstDate)}</span>
            {hoveredDate && <span className="hovered">{formatDate(hoveredDate)}</span>}
            <span>{formatDate(lastDate)}</span>
          </span>
        </p>
        {sites.map((site) => (
          <SiteRow key={site.url} site={site} column={column} onHover={setHovered} />
        ))}
      </section>
      <footer>Checked every day at 08:00 in Brasília.</footer>
    </Page>
  );
}

export default function App() {
  const [sites, setSites] = useState<Site[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    loadSites().then(setSites).catch(() => setFailed(true));
  }, []);

  if (failed) return <Page message="Could not load the results. Reload the page to try again." />;
  if (!sites) {
    return (
      <Page message="Loading results">
        <div className="board skeleton" />
      </Page>
    );
  }
  if (sites.length === 0) return <Page message="No data yet. Results appear after the first check runs." />;
  return <Board sites={sites} />;
}
