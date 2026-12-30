import type { CSSProperties } from "react";

export type Check = {
  up: boolean;
  statusCode: number | string | null;
  ms: number | null;
  checkedAt: string;
  screenshot?: string;
  domainExpires?: string | null;
  domainChanged?: string | null;
};

export type Site = {
  url: string;
  checks: Check[];
};

export const HISTORY_SIZE = 30;

export function formatDate(date: string) {
  return new Date(date).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function formatFullDate(date: string) {
  return new Date(date).toLocaleDateString("en-US", { dateStyle: "medium" });
}

export function formatTime(date: string) {
  return new Date(date).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
}

// empty slots on the left so the days line up
export function toSlots(checks: Check[]): (Check | null)[] {
  const emptySlots = Math.max(HISTORY_SIZE - checks.length, 0);
  return [...Array<null>(emptySlots).fill(null), ...checks];
}

function siteName(url: string) {
  return url.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");
}

function tickClass(check: Check | null, selected: boolean) {
  const state = !check ? "empty" : check.up ? "up" : "failed";
  return `tick ${state}${selected ? " selected" : ""}`;
}

// taller = slower
function tickHeight(check: Check | null, slowest: number) {
  if (!check || !check.up) return 1;
  return 0.3 + (check.ms! / slowest) * 0.7;
}

function Result({ check }: { check: Check | null }) {
  if (!check) return <span className="result">No data</span>;
  if (check.up) return <span className="result">{check.ms} ms</span>;
  return (
    <span className="result failed">{typeof check.statusCode === "number" ? `Error ${check.statusCode}` : (check.statusCode ?? "Down")}</span>
  );
}

function Domain({ check }: { check: Check }) {
  if (!check.domainExpires) return null;
  const daysLeft = (Date.parse(check.domainExpires) - Date.now()) / 86_400_000;
  return (
    <>
      <span className={daysLeft < 30 ? "expiring" : undefined}>
        Domain expires {formatFullDate(check.domainExpires)}
      </span>
      {check.domainChanged && <span>Domain last changed {formatFullDate(check.domainChanged)}</span>}
    </>
  );
}

type Props = {
  site: Site;
  column: number;
  onHover: (column: number) => void;
};

export default function SiteRow({ site, column, onHover }: Props) {
  const slots = toSlots(site.checks);
  const upCount = site.checks.filter((check) => check.up).length;
  const uptime = Math.floor((upCount / site.checks.length) * 100);
  const slowest = Math.max(...site.checks.map((check) => check.ms ?? 0), 1);

  return (
    <div className="row">
      <div className="name">
        <a href={site.url} target="_blank" rel="noreferrer">
          {siteName(site.url)}
        </a>
        <span>{uptime}% uptime</span>
        <Domain check={site.checks[site.checks.length - 1]} />
      </div>
      <div className="ticks" role="img" aria-label={`${upCount} of the last ${site.checks.length} checks were up`}>
        {slots.map((check, index) => (
          <span
            key={index}
            className={tickClass(check, index === column)}
            style={{ "--height": tickHeight(check, slowest), "--index": index } as CSSProperties}
            onPointerEnter={check ? () => onHover(index) : undefined}
          >
            {check?.screenshot && (
              <img loading="lazy" src={`/screenshots/${check.screenshot}`} alt="" width="640" height="400" />
            )}
          </span>
        ))}
      </div>
      <Result check={slots[column]} />
    </div>
  );
}
