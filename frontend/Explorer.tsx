import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { init, use } from "echarts/core";
import { LineChart } from "echarts/charts";
import {
  GridComponent,
  MarkAreaComponent,
  MarkPointComponent,
} from "echarts/components";
import { LabelLayout } from "echarts/features";
import { CanvasRenderer } from "echarts/renderers";
import style from "./design.css?inline";
use([
  LabelLayout,
  GridComponent,
  LineChart,
  CanvasRenderer,
  MarkAreaComponent,
  MarkPointComponent,
]);
const token = location.hash.slice(1);
history.replaceState(null, "", "/");
const names: Record<string, string> = {
  HiTec: "Technology",
  Utils: "Utilities",
  NoDur: "Consumer nondurables",
  Durbl: "Consumer durables",
  Enrgy: "Energy",
  Manuf: "Manufacturing",
  Telcm: "Telecom",
  Shops: "Retail & services",
  Hlth: "Healthcare",
  Other: "Other industries",
  Basket: "Mixed basket",
};
const colors = ["#58e3be", "#ffb670", "#aba1ff"],
  patterns = ["solid", "dashed", "dotted"];
const initial = {
  first: "HiTec",
  second: "Utils",
  start: "2020-01-01",
  end: "2020-12-31",
  basket: true,
};
type Query = typeof initial;
type Day = string | null;
type Track = {
  growth: number[];
  drawdown_pct: number[];
  final: number;
  return_pct: number;
  max_drawdown_pct: number;
  peak: Day;
  trough: Day;
  recovery: Day;
  status: string;
};
type Result = {
  source: { mode: string; validated: string; stale: boolean };
  series: Record<string, Track>;
  sessions: number;
  dates: Day[];
};
const date = (s: Day) =>
  s
    ? new Date(s).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
        timeZone: "UTC",
      })
    : "Start";
const pct = (v: number) => (v > 0 ? "+" : "") + v.toFixed(2) + "%";
async function read(path: string, signal?: AbortSignal) {
  const res = await fetch("/v1/" + path, {
    headers: { "X-Finlens": token },
    cache: "no-store",
    signal,
  });
  if (!res.ok)
    throw Error(
      res.status === 422
        ? "Choose a period that includes a trading day."
        : "Session unavailable. Reopen the link printed by the launcher.",
    );
  return res.json();
}
function Chart({
  result,
  focus,
  zoom,
}: {
  result: Result;
  focus: string;
  zoom: (a: string, b: string) => void;
}) {
  const box = useRef<HTMLDivElement>(null),
    [point, setPoint] = useState<number | null>(null);
  const lines = Object.entries(result.series),
    dates = result.dates,
    n = dates.length - 1;
  const select = useRef(zoom);
  select.current = zoom;
  useEffect(() => {
    const el = box.current!,
      plot = init(el, undefined, { renderer: "canvas" });
    let cursor: number | null = null,
      anchor: number | null = null;
    const margin = () => (el.clientWidth >= 610 ? 104 : 14);
    const x = (i: number) => 48 + (i * (el.clientWidth - 48 - margin())) / n;
    const index = (e: PointerEvent) =>
      Math.max(
        0,
        Math.min(
          n,
          Math.round(
            ((e.clientX - el.getBoundingClientRect().left - 48) * n) /
              (el.clientWidth - 48 - margin()),
          ),
        ),
      );
    const draw = () => {
      plot.resize();
      const w = el.clientWidth,
        h = el.clientHeight;
      plot.setOption(
        {
          animation: false,
          grid: [
            {
              left: 48,
              right: margin(),
              top: 40,
              height: Math.round(h * 0.46),
            },
            {
              left: 48,
              right: margin(),
              top: Math.round(h * 0.66),
              bottom: 34,
            },
          ],
          xAxis: [0, 1].map((i) => ({
            type: "category",
            gridIndex: i,
            boundaryGap: false,
            data: dates.map((d) => d || "Base"),
            axisTick: { show: false },
            axisLine: { show: false },
            splitLine: { show: true, lineStyle: { color: "#222a33" } },
            axisLabel: {
              show: i === 1,
              hideOverlap: true,
              interval: Math.max(
                0,
                Math.ceil(
                  n / Math.max(2, Math.floor((w - 48 - margin()) / 95)),
                ) - 1,
              ),
              color: "#acb8c6",
              margin: 14,
              formatter: (s: string) =>
                s === "Base" || s === dates[0]
                  ? "Base"
                  : n > 365
                    ? s.slice(0, 7)
                    : date(s).slice(0, -5),
            },
          })),
          yAxis: [0, 1].map((i) => ({
            type: "value",
            gridIndex: i,
            scale: true,
            ...(i
              ? {
                  max: 0,
                  min: (p: { min: number }) => (p.min === 0 ? -1 : undefined),
                }
              : {}),
            splitNumber: i ? 3 : 5,
            axisLabel: {
              color: "#acb8c6",
              formatter: (v: number) => Number(v.toFixed(2)) + (i ? "%" : ""),
            },
            splitLine: { lineStyle: { color: "#28303b" } },
          })),
          series: [0, 1].flatMap((i) =>
            lines.map(([key, t], j) => {
              const values = i ? t.drawdown_pct : t.growth,
                marked = focus === key && t.trough;
              const low = dates.indexOf(t.trough),
                high = dates.indexOf(t.peak);
              return {
                type: "line",
                xAxisIndex: i,
                yAxisIndex: i,
                data: values,
                showSymbol: false,
                silent: true,
                clip: true,
                endLabel: {
                  show: w >= 610,
                  color: colors[j],
                  fontSize: 11,
                  formatter: key + " " + values[n].toFixed(2) + (i ? "%" : ""),
                },
                labelLayout: { moveOverlap: "shiftY" },
                lineStyle: {
                  type: patterns[j],
                  width: j === 0 ? 2 : 1.8,
                  color: colors[j],
                  opacity: focus && !marked ? 0.35 : 1,
                },
                areaStyle:
                  !j && !focus
                    ? { color: colors[j], opacity: 0.065 }
                    : undefined,
                markArea: marked
                  ? {
                      silent: true,
                      itemStyle: { color: colors[j] + "18" },
                      data: [[{ xAxis: high }, { xAxis: low }]],
                    }
                  : undefined,
                markPoint: marked
                  ? {
                      symbol: "circle",
                      symbolSize: 9,
                      label: { show: false },
                      itemStyle: {
                        borderColor: colors[j],
                        borderWidth: 2,
                        color: "#101519",
                      },
                      data: [high, low].map((k) => ({ coord: [k, values[k]] })),
                    }
                  : undefined,
              };
            }),
          ),
        },
        true,
      );
    };
    const mark = (i: number | null) => {
      cursor = i;
      setPoint(i);
      const marker = el.parentElement!.querySelector<HTMLElement>(".marker")!;
      marker.hidden = i === null;
      if (i !== null) {
        marker.style.left = x(Math.min(i, anchor ?? i)) + "px";
        marker.style.width = Math.abs(x(i) - x(anchor ?? i)) + "px";
      }
    };
    const down = (e: PointerEvent) => {
      el.setPointerCapture(e.pointerId);
      anchor = index(e);
      mark(anchor);
    };
    const move = (e: PointerEvent) => mark(index(e));
    const up = (e: PointerEvent) => {
      if (anchor === null) return;
      const i = index(e),
        a = Math.min(anchor, i),
        b = Math.max(anchor, i);
      anchor = null;
      if (b - a >= 2) {
        mark(null);
        select.current(dates[a + 1]!, dates[b]!);
      } else mark(i);
    };
    const leave = () => {
      if (anchor === null) mark(null);
    };
    const cancel = () => {
      anchor = null;
      mark(null);
    };
    const keys = (e: KeyboardEvent) => {
      let i = cursor ?? n;
      if (e.key === "Escape") cancel();
      else if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key))
        mark(
          e.key === "Home"
            ? 0
            : e.key === "End"
              ? n
              : Math.max(0, Math.min(n, i + (e.key === "ArrowLeft" ? -1 : 1))),
        );
      else if (e.key === "+" || e.key === "=") {
        const count = Math.ceil(n / 2),
          a = Math.max(1, Math.min(n - count + 1, i - Math.floor(count / 2)));
        select.current(dates[a]!, dates[a + count - 1]!);
      } else return;
      e.preventDefault();
    };
    el.onpointerdown = down;
    el.onpointermove = move;
    el.onpointerup = up;
    el.onpointerleave = leave;
    el.onpointercancel = cancel;
    el.onkeydown = keys;
    el.onblur = cancel;
    const observer = new ResizeObserver(() => {
      cancel();
      draw();
    });
    observer.observe(el);
    cancel();
    draw();
    return () => {
      observer.disconnect();
      plot.dispose();
      el.onpointerdown =
        el.onpointermove =
        el.onpointerup =
        el.onpointerleave =
        el.onpointercancel =
        el.onkeydown =
        el.onblur =
          null;
    };
  }, [result, focus]);
  const p = point !== null && point <= n ? point : null;
  return (
    <div className="graph">
      <div
        ref={box}
        tabIndex={0}
        className="canvas"
        role="group"
        aria-label="Growth and drawdown. Arrows inspect, plus zooms in, Escape clears."
      />
      <div className="marker" hidden />
      <div className="caption">
        Value <span>100 is the start. 110 means a 10% gain.</span>
      </div>
      <div className="caption lower">
        Drawdown <span>0% is a high. −10% means 10% below it.</span>
      </div>
      {p !== null && (
        <div
          className="tooltip"
          role="status"
          style={p > n / 2 ? { left: 12 } : { right: 12 }}
        >
          {date(dates[p])} · Value / Drawdown
          {lines.map(([k, t], j) => (
            <div key={k} style={{ color: colors[j] }}>
              {names[k]}{" "}
              <b>
                {t.growth[p].toFixed(2)} / {pct(t.drawdown_pct[p])}
              </b>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
function Spark({ track, color }: { track: Track; color: string }) {
  const a = track.growth,
    min = Math.min(...a),
    span = Math.max(...a) - min || 1;
  const stride = Math.ceil(a.length / 140);
  const points = a
    .map((v, i) =>
      i % stride === 0 || i === a.length - 1
        ? ((i * 76) / (a.length - 1)).toFixed(1) +
          "," +
          (24 - (22 * (v - min)) / span).toFixed(1)
        : "",
    )
    .filter(Boolean);
  return (
    <svg width="78" height="27" aria-hidden="true">
      <polyline
        points={points.join(" ")}
        stroke={color}
        fill="none"
        strokeWidth="1.4"
      />
    </svg>
  );
}
type Metric = "return_pct" | "volatility_pct" | "max_drawdown_pct";
type Summary = Omit<Track, "growth" | "drawdown_pct"> & {
  volatility_pct: number | null;
  sessions_to_recover: number | null;
};
type Board = {
  first: string;
  last: string;
  sessions: number;
  rows: Record<string, Summary>;
};
const metrics: Record<Metric, string> = {
  return_pct: "Total return",
  volatility_pct: "Annualised volatility",
  max_drawdown_pct: "Worst drop",
};
const questions: Record<Metric, string> = {
  return_pct: "Highest return",
  volatility_pct: "Least fluctuation",
  max_drawdown_pct: "Smallest drop",
};
const descriptions: Record<Metric, string> = {
  return_pct:
    "How much did 100 gain or lose over the whole period? A return of +15% means 100 became 115.",
  volatility_pct:
    "Which industry had the steadiest daily moves? Lower volatility means smaller swings on average. It measures both upward and downward moves on a yearly scale.",
  max_drawdown_pct:
    "How far did each industry fall from a previous high? A drop of −10% is smaller than −30%. A value closer to zero means a smaller loss.",
};
function Rankings({
  query,
  result,
  compare,
  periods,
}: {
  query: Query;
  result: Result;
  compare: (a: string, b: string) => void;
  periods: React.ReactNode;
}) {
  const [board, setBoard] = useState<Board>(),
    [failure, setFailure] = useState(""),
    [metric, setMetric] = useState<Metric>("return_pct"),
    [reverse, setReverse] = useState(false),
    [selected, setSelected] = useState(""),
    [peer, setPeer] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    setBoard(undefined);
    setFailure("");
    setSelected("");
    setPeer("");
    read(
      "rankings?" + new URLSearchParams({ start: query.start, end: query.end }),
      controller.signal,
    )
      .then((b: Board) => {
        if (controller.signal.aborted) return;
        if (
          b.first !== result.dates[1] ||
          b.last !== result.dates.at(-1) ||
          b.sessions !== result.sessions ||
          Object.keys(b.rows).length !== 10
        )
          throw Error("Dates differ. Restart the launcher to verify the data.");
        setBoard(b);
      })
      .catch((e) => {
        if (!controller.signal.aborted)
          setFailure(
            e instanceof TypeError
              ? "Connection lost. Restart the launcher."
              : e.message,
          );
      });
    return () => controller.abort();
  }, [query.start, query.end]);
  if (failure) return <p role="alert">{failure}</p>;
  if (!board) return <p role="status">Checking all ten industries…</p>;
  const value = (k: string) => board.rows[k][metric] ?? 0;
  const order = (metric === "volatility_pct" ? 1 : -1) * (reverse ? -1 : 1);
  const codes = Object.keys(board.rows).sort(
    (a, b) => order * (value(a) - value(b)) || names[a].localeCompare(names[b]),
  );
  const one = board.sessions === 1,
    missing = one && metric === "volatility_pct";
  const leader = codes[0],
    active = selected || leader,
    row = board.rows[active],
    other = peer && peer !== active ? peer : codes.find((k) => k !== active)!;
  const limits = codes.map(value);
  const lo = Math.min(...limits, 0),
    hi = Math.max(...limits, 0),
    span = hi - lo || 1;
  const position = (v: number) => (100 * (v - lo)) / span;
  const show = (v: number | null, m: Metric) =>
    v === null ? "—" : m === "volatility_pct" ? v.toFixed(2) + "%" : pct(v);
  const ties = codes.filter((k) => value(k) === value(leader));
  const title =
    metric === "return_pct"
      ? reverse
        ? "Lowest return"
        : "Highest return"
      : metric === "volatility_pct"
        ? reverse
          ? "Most fluctuation"
          : "Least fluctuation"
        : reverse
          ? "Deepest drop"
          : "Smallest drop";
  return (
    <div className="ranking">
      <div className="ranktop">
        {periods}
        <span>
          {date(board.first)} – {date(board.last)} ·{" "}
          {board.sessions.toLocaleString("en-US")}{" "}
          {one ? "session" : "sessions"}
        </span>
      </div>
      <div className="questions">
        {(Object.keys(questions) as Metric[]).map((m) => (
          <button
            key={m}
            aria-pressed={m === metric}
            onClick={() => {
              setMetric(m);
              setReverse(false);
              setSelected("");
              setPeer("");
            }}
          >
            {questions[m]}
          </button>
        ))}
        <button
          className="push"
          disabled={missing}
          onClick={() => {
            setReverse(!reverse);
            setSelected("");
            setPeer("");
          }}
        >
          ⇅ Reverse order
        </button>
      </div>
      <p className="explain">{descriptions[metric]}</p>
      <p className="story" aria-live="polite">
        {missing
          ? "Volatility needs at least two trading days. Widen the date range to compare swings."
          : title +
            " · " +
            (ties.length > 1
              ? ties.length + " industries tied"
              : names[leader]) +
            " at " +
            show(value(leader), metric)}
      </p>
      <section>
        <article>
          <div className="rankline rankhead">
            <span>Industry</span>
            <span>{metrics[metric]}</span>
            <span>Ended at</span>
          </div>
          {codes.map((k, i) => {
            const v = value(k),
              x = position(0),
              rank = codes.findIndex((c) => value(c) === v) + 1;
            return (
              <button
                key={k}
                className="rankline"
                aria-pressed={k === active}
                onClick={() => {
                  setSelected(k);
                  setPeer("");
                }}
              >
                <span>
                  <em>{missing ? "–" : String(rank).padStart(2, "0")}</em>
                  {names[k]}
                </span>
                <span className="scale">
                  {!missing && (
                    <span className="bar">
                      <span className="zero" style={{ left: x + "%" }} />
                      <span
                        className="fill"
                        style={{
                          left: Math.min(x, position(v)) + "%",
                          width: (Math.abs(v) * 100) / span + "%",
                          background:
                            metric === "volatility_pct"
                              ? "#aba1ff"
                              : v < 0
                                ? "#ffb670"
                                : "var(--mint)",
                        }}
                      />
                    </span>
                  )}
                  <b>{show(board.rows[k][metric], metric)}</b>
                </span>
                <span>{board.rows[k].final.toFixed(2)}</span>
              </button>
            );
          })}
          <footer>
            Select an industry to see its biggest fall and when it recovered.
            The mixed basket is excluded.
          </footer>
        </article>
        <aside className="detail">
          <label>Selected industry</label>
          <h2>{names[active]}</h2>
          <p>
            100 became <b>{row.final.toFixed(2)}</b>.
          </p>
          {(Object.keys(metrics) as Metric[]).map((m) => (
            <div className="row" key={m}>
              {metrics[m]} <span>{show(row[m], m)}</span>
            </div>
          ))}
          <div className="timeline">
            {row.trough ? (
              <>
                <div>
                  Previous high <b>{date(row.peak)}</b>
                </div>
                <div>
                  Lowest point <b>{date(row.trough)}</b>
                </div>
                <div>
                  Recovered{" "}
                  <b>
                    {row.recovery ? date(row.recovery) : "Not by period end"}
                  </b>
                </div>
                {row.recovery && (
                  <p>
                    It took {row.sessions_to_recover} trading{" "}
                    {row.sessions_to_recover === 1 ? "day" : "days"} after the
                    low to regain that high.
                  </p>
                )}
              </>
            ) : (
              <p>No fall below a previous high during this period.</p>
            )}
          </div>
          <label htmlFor="peer">Compare with</label>
          <select
            id="peer"
            value={other}
            onChange={(e) => setPeer(e.target.value)}
          >
            {codes
              .filter((k) => k !== active)
              .map((k) => (
                <option value={k} key={k}>
                  {names[k]}
                </option>
              ))}
          </select>
          <button className="compare" onClick={() => compare(active, other)}>
            Compare on chart →
          </button>
        </aside>
      </section>
    </div>
  );
}

type LabData = Board & {
  codes: string[];
  matrix: (number | null)[][];
  pair_count: number;
  mean: number | null;
  months: {
    month: string;
    first: string;
    last: string;
    opening: number[];
    closing: number[];
    reset: boolean;
  }[];
  comparison: Record<
    Metric,
    {
      better: number;
      worse: number;
      tied: number;
      gap_pp: Record<string, number>;
    } | null
  >;
};
const shorts = [
  "Nondur.",
  "Durables",
  "Manuf.",
  "Energy",
  "Tech",
  "Telecom",
  "Retail",
  "Health",
  "Utilities",
  "Other",
];
function Portfolio({
  query,
  result,
  periods,
  chart,
}: {
  query: Query;
  result: Result;
  periods: React.ReactNode;
  chart: (a: string, b: string) => void;
}) {
  const [data, setData] = useState<LabData>(),
    [error, setError] = useState(""),
    [pick, setPick] = useState(query.first),
    [pair, setPair] = useState([4, 8]),
    [month, setMonth] = useState(0),
    [tab, setTab] = useState(0);
  useEffect(() => {
    const c = new AbortController();
    setData(undefined);
    setError("");
    read(
      "portfolio?" +
        new URLSearchParams({ start: query.start, end: query.end }),
      c.signal,
    )
      .then((d: LabData) => {
        if (c.signal.aborted) return;
        if (
          d.first !== result.dates[1] ||
          d.last !== result.dates.at(-1) ||
          d.sessions !== result.sessions
        )
          throw Error("Dates differ. Restart to verify the data.");
        setMonth(d.months.length - 1);
        setData(d);
        setPair([d.codes.indexOf(query.first), d.codes.indexOf(query.second)]);
      })
      .catch((e) => {
        if (!c.signal.aborted)
          setError(
            e instanceof TypeError
              ? "Connection lost. Restart the launcher."
              : e.message,
          );
      });
    return () => c.abort();
  }, [query.start, query.end]);
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p role="status">Checking the monthly basket…</p>;
  const b = data.rows.Basket,
    solo = data.rows[pick],
    m = data.months[month],
    codes = data.codes;
  const [x, y] = pair,
    cor = data.matrix[x][y];
  const diff = data.comparison.max_drawdown_pct!.gap_pp[pick];
  const rows: Metric[] = ["return_pct", "volatility_pct", "max_drawdown_pct"];
  const answers = ["Higher return", "Lower volatility", "Smaller drop"];
  const show = (v: number | null, k: Metric) =>
    v === null ? "—" : k === "volatility_pct" ? v.toFixed(2) + "%" : pct(v);
  const drift = Math.max(0.1, ...m.closing.map((v) => Math.abs(v - 10)));
  const shade = (n: number | null) =>
    n === null
      ? "#202935"
      : n >= 0
        ? "rgba(79,221,184," + (0.05 + 0.86 * n) + ")"
        : "rgba(255,171,96," + (0.05 - 0.86 * n) + ")";
  return (
    <div className="lab">
      <div className="ranktop">
        {periods}
        <span>
          {date(data.first)} – {date(data.last)} ·{" "}
          {data.sessions.toLocaleString("en-US")}{" "}
          {data.sessions === 1 ? "session" : "sessions"}
        </span>
      </div>
      <div className="labtabs">
        {["Risk comparison", "Monthly weights", "Correlation map"].map(
          (text, i) => (
            <button
              key={text}
              aria-pressed={tab === i}
              onClick={() => setTab(i)}
            >
              {text}
            </button>
          ),
        )}
      </div>
      {tab === 0 ? (
        <section>
          <article>
            <div className="labtitle">
              <h2>Ten industries or one?</h2>
              <select
                aria-label="Single industry"
                value={pick}
                onChange={(e) => setPick(e.target.value)}
              >
                {codes.map((k) => (
                  <option value={k} key={k}>
                    {names[k]}
                  </option>
                ))}
              </select>
            </div>
            <p className="explain">
              Start with 100. Put all of it in {names[pick]}, or split it
              equally across ten industries and restore that split each month.
            </p>
            <div className="finish">
              <span>
                <i /> Mixed basket <b>{b.final.toFixed(2)}</b>
              </span>
              <span>
                <i /> {names[pick]} <b>{solo.final.toFixed(2)}</b>
              </span>
            </div>
            {rows.map((k) => {
              const a = b[k],
                v = solo[k],
                width = Math.max(Math.abs(a ?? 0), Math.abs(v ?? 0), 0.00001);
              return (
                <div className="duo" key={k}>
                  <div className="row">
                    <b>{metrics[k]}</b>
                    <span>
                      {k === "return_pct"
                        ? "Higher is better"
                        : k === "volatility_pct"
                          ? "Lower means steadier"
                          : "Closer to zero is better"}
                    </span>
                  </div>
                  {a === null ? (
                    <p>At least two trading days are needed.</p>
                  ) : (
                    [a, v].map((num, i) => (
                      <div className="measure" key={i}>
                        <span>{i ? names[pick] : "Mixed basket"}</span>
                        <div>
                          <div
                            style={{
                              width: (Math.abs(num ?? 0) / width) * 100 + "%",
                              background: i ? colors[0] : colors[2],
                            }}
                          />
                        </div>
                        <b>{show(num, k)}</b>
                      </div>
                    ))
                  )}
                </div>
              );
            })}
            <footer>
              Bar length shows size within each measure. Check the + or − sign
              for direction.
            </footer>
          </article>
          <aside className="labside">
            <label>Diversification</label>
            <h2>Did the basket help?</h2>
            <p aria-live="polite">
              {Math.abs(diff) < 1e-9
                ? "Both had the same worst drop."
                : "The basket’s worst fall was " +
                  Math.abs(diff).toFixed(2) +
                  " percentage points " +
                  (diff > 0 ? "smaller" : "larger") +
                  " than that of " +
                  names[pick] +
                  "."}
            </p>
            <p>
              Here’s how often the basket did better than the ten individual
              industries.
            </p>
            {rows.map((k, i) => {
              const z = data.comparison[k];
              return (
                <div key={k} className="wins">
                  <div className="row">
                    {answers[i]} <b>{z ? z.better + " / 10" : "Unavailable"}</b>
                  </div>
                  {z && (
                    <>
                      <div className="ticks">
                        {Array.from({ length: 10 }, (_, j) => (
                          <span
                            key={j}
                            style={{
                              background:
                                j < z.better
                                  ? colors[0]
                                  : j < z.better + z.tied
                                    ? "#aaa"
                                    : "#394451",
                            }}
                          />
                        ))}
                      </div>
                      {z.tied > 0 && <div>{z.tied} tied</div>}
                    </>
                  )}
                </div>
              );
            })}
            <button className="compare" onClick={() => setTab(1)}>
              See how the split changed →
            </button>
          </aside>
        </section>
      ) : tab === 1 ? (
        <section>
          <article>
            <div className="labtitle">
              <h2>How the 10% shares changed</h2>
              <select
                aria-label="Month"
                value={month}
                onChange={(e) => setMonth(+e.target.value)}
              >
                {data.months.map((v, i) => (
                  <option value={i} key={v.month}>
                    {date(v.first).replace(/^\d+\s+/, "")}
                  </option>
                ))}
              </select>
            </div>
            <div className="scrub">
              <button
                disabled={!month}
                onClick={() => setMonth(month - 1)}
                aria-label="Previous month"
              >
                ←
              </button>
              <input
                aria-label="Move through months"
                type="range"
                min={0}
                max={data.months.length - 1}
                value={month}
                disabled={data.months.length < 2}
                onChange={(e) => setMonth(+e.target.value)}
              />
              <button
                aria-label="Next month"
                disabled={month === data.months.length - 1}
                onClick={() => setMonth(month + 1)}
              >
                →
              </button>
            </div>
            <div className="weight headrow">
              <span>Industry</span>
              <span>Opening</span>
              <span>Close vs 10% target</span>
              <span>Closing</span>
            </div>
            {codes.map((k, i) => {
              const v = m.closing[i] - 10,
                w = (48 * Math.abs(v)) / drift;
              return (
                <div className="weight" key={k}>
                  <span>{names[k]}</span>
                  <span>{m.opening[i].toFixed(2)}%</span>
                  <div className="drift">
                    <div
                      style={{
                        left: (v < 0 ? 50 - w : 50) + "%",
                        width: w + "%",
                        background: v < 0 ? colors[1] : colors[0],
                      }}
                    />
                  </div>
                  <span>{m.closing[i].toFixed(2)}%</span>
                </div>
              );
            })}
          </article>
          <aside className="labside">
            <label>Allocation</label>
            <h2>{date(m.first).replace(/^\d+\s+/, "")}</h2>
            <p>
              {date(m.first)} – {date(m.last)}
            </p>
            <p>
              {m.reset
                ? "Each industry started this month at 10%."
                : "This selection begins partway through a month. Opening shares include earlier changes."}
            </p>
            <p>
              Industries that grow faster than the basket take up more space in
              it. This change in share is called weight drift.
            </p>
            <p>
              Bars to the left are below 10%. Bars to the right are above it.
              The scale adjusts each month.
            </p>
            <p>
              Closing shares are shown before any reset. At the next month’s
              first session the basket starts at 10% each again.
            </p>
            <button className="compare" onClick={() => setTab(2)}>
              Explore how industries move →
            </button>
          </aside>
        </section>
      ) : (
        <section>
          <article>
            <h2>Which industries moved together?</h2>
            <p className="explain">
              Select a square to compare two industries. The stronger the
              colour, the stronger their relationship.
            </p>
            <div className="mapscroll">
              <div className="matrix">
                <span />
                {codes.map((k, j) => (
                  <span key={k} title={names[k]}>
                    {shorts[j]}
                  </span>
                ))}
                {codes.map((k, i) => [
                  <span key={k} title={names[k]}>
                    {shorts[i]}
                  </span>,
                  ...data.matrix[i].map((v, j) => (
                    <button
                      key={k + "-" + j}
                      disabled={i === j || v === null}
                      aria-pressed={i === x && j === y}
                      aria-label={
                        names[k] +
                        " and " +
                        names[codes[j]] +
                        " " +
                        ((v === null
                          ? null
                          : Math.abs(v) < 0.005
                            ? "0.00"
                            : v.toFixed(2)) ?? "unavailable")
                      }
                      style={{
                        background: i === j ? "#1a2129" : shade(v),
                        color:
                          i !== j && Math.abs(v ?? 0) > 0.58
                            ? "#081514"
                            : "#ecf0f4",
                      }}
                      onClick={() => setPair([i, j])}
                    >
                      {i === j
                        ? "·"
                        : ((v === null
                            ? null
                            : Math.abs(v) < 0.005
                              ? "0.00"
                              : v.toFixed(2)) ?? "—")}
                    </button>
                  )),
                ])}
              </div>
            </div>
            <div className="legend45">
              <span>−1 Opposite</span>
              <span>0 Weak linear link</span>
              <span>+1 Together</span>
            </div>
          </article>
          <aside className="labside">
            <label>Daily return correlation</label>
            <h2>
              {names[codes[x]]} &amp; {names[codes[y]]}
            </h2>
            <div className="score45" aria-live="polite">
              {cor?.toFixed(3) ?? "—"}
            </div>
            <p>
              {cor === null
                ? "Correlation needs at least two observations and some variation in both industries."
                : Math.abs(cor) < 0.1
                  ? "There was little linear relationship between their daily returns."
                  : cor > 0
                    ? "Higher returns in one tended to go with higher returns in the other."
                    : "Higher returns in one tended to go with lower returns in the other."}
            </p>
            <p>
              {data.mean !== null
                ? "Average across " +
                  data.pair_count +
                  " distinct pairs was " +
                  data.mean.toFixed(3) +
                  ". "
                : ""}
              Correlation measures how returns move together. It does not
              measure profit or explain cause.
            </p>
            {data.sessions < 20 && (
              <p>
                Very few days are selected. Try a longer period before
                interpreting the numbers.
              </p>
            )}
            <button
              className="compare"
              onClick={() => chart(codes[x], codes[y])}
            >
              Compare on chart →
            </button>
          </aside>
        </section>
      )}
    </div>
  );
}

function App() {
  const [lab, setLab] = useState(false);
  const [rank, setRank] = useState(false);
  const [q, setQ] = useState(initial),
    [pending, setPending] = useState(true),
    [result, setResult] = useState<Result>(),
    [error, setError] = useState(""),
    [warning, setWarning] = useState(""),
    [focus, setFocus] = useState(""),
    [history, setHistory] = useState<Query[]>([]),
    [range, setRange] = useState([initial.start, initial.end]);
  const guide = useRef<HTMLDialogElement>(null);
  const committed = useRef(initial);
  useEffect(() => {
    const controller = new AbortController();
    setPending(true);
    setError("");
    const params = new URLSearchParams({ ...q, basket: String(q.basket) });
    read("compare?" + params, controller.signal)
      .then((r: Result) => {
        if (controller.signal.aborted) return;
        setResult(r);
        committed.current = q;
        setFocus("");
        setRange([q.start, q.end]);
        setWarning(
          r.source.stale
            ? "Source changed. Restart to verify the new files."
            : "",
        );
      })
      .catch((e) => {
        if (!controller.signal.aborted)
          setError(
            e instanceof TypeError
              ? "Connection lost. Restart the launcher."
              : e.message,
          );
      })
      .finally(() => {
        if (!controller.signal.aborted) setPending(false);
      });
    return () => controller.abort();
  }, [q]);
  useEffect(() => {
    const id = setInterval(
      () =>
        read("status")
          .then((s) =>
            setWarning(
              s.stale
                ? "Source changed. Showing the last verified data. Restart to check again."
                : "",
            ),
          )
          .catch(() =>
            setWarning("Disconnected. Showing the last verified data."),
          ),
      15000,
    );
    return () => clearInterval(id);
  }, []);
  const change = (patch: Partial<Query>) => {
    const next = { ...committed.current, ...patch };
    if (!next.start || !next.end || next.start > next.end) {
      setError("Enter a valid start and end date.");
      return;
    }
    setHistory((h) => [...h.slice(-19), committed.current]);
    setQ(next);
  };
  const lines = Object.entries(result?.series ?? {});
  const lead = Math.max(...lines.map(([, t]) => t.final)),
    drop = Math.min(...lines.map(([, t]) => t.max_drawdown_pct));
  const who = (key: "final" | "max_drawdown_pct", n: number) =>
    lines
      .filter(([, t]) => t[key] === n)
      .map(([k]) => names[k])
      .join(" and ");
  const first = who("final", lead),
    deepest = who("max_drawdown_pct", drop);
  const t = result?.series[focus],
    privateMode = result?.source.mode === "private";
  const current = committed.current;
  const periods = (
    <div className="periods">
      {[
        ["2008", "2008-01-01", "2008-12-31"],
        ["Feb–Apr 2020", "2020-02-01", "2020-04-30"],
        ["2020", "2020-01-01", "2020-12-31"],
        ["2025", "2025-01-01", "2025-12-31"],
        ["Full study", "2000-01-01", "2025-12-31"],
      ].map(([title, start, end]) => (
        <button
          key={title}
          aria-pressed={current.start === start && current.end === end}
          onClick={() => change({ start, end })}
        >
          {title}
        </button>
      ))}
    </div>
  );
  return (
    <>
      <style>{style}</style>
      <header>
        <strong>FINLENS</strong>
        <small>
          {!result
            ? "Connecting"
            : privateMode
              ? "Private history"
              : "Synthetic test"}
        </small>
        <button onClick={() => guide.current?.showModal()}>Chart guide</button>
      </header>
      <main>
        <nav aria-label="Analysis">
          <button
            aria-pressed={!rank && !lab}
            onClick={() => {
              setLab(false);
              setRank(false);
            }}
          >
            Chart explorer
          </button>
          <button
            aria-pressed={rank}
            onClick={() => {
              setLab(false);
              setRank(true);
            }}
          >
            Industry rankings
          </button>
          <button
            aria-pressed={lab}
            onClick={() => {
              setLab(true);
              setRank(false);
            }}
          >
            Portfolio Lab
          </button>
        </nav>
        <div className="top">
          <div>
            <label>Industry explorer &nbsp; / &nbsp; 2000–2025</label>
            <h1>
              {lab
                ? "Did spreading the risk help?"
                : rank
                  ? "How did the ten industries compare?"
                  : "What happened to 100?"}
            </h1>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              change({ start: range[0], end: range[1] });
            }}
          >
            {range.map((d, i) => (
              <input
                type="date"
                key={i}
                min="2000-01-01"
                max="2025-12-31"
                required
                aria-label={i ? "End date" : "Start date"}
                value={d}
                onChange={(e) =>
                  setRange(
                    i ? [range[0], e.target.value] : [e.target.value, range[1]],
                  )
                }
              />
            ))}
            <button>Apply</button>
          </form>
        </div>
        {warning && <p role="alert">{warning}</p>}
        {error && (
          <p role="alert">
            {error} {result ? "Previous results remain visible." : ""}
          </p>
        )}
        {result && (
          <>
            {lab ? (
              <Portfolio
                query={current}
                result={result}
                periods={periods}
                chart={(first, second) => {
                  change({ first, second, basket: true });
                  setLab(false);
                  window.scrollTo(0, 0);
                }}
              />
            ) : rank ? (
              <Rankings
                key={current.start + current.end}
                query={current}
                result={result}
                periods={periods}
                compare={(first, second) => {
                  change({ first, second, basket: false });
                  setRank(false);
                  window.scrollTo(0, 0);
                }}
              />
            ) : (
              <>
                <p className="story" aria-live="polite">
                  {first} finished highest. 100 became {lead.toFixed(2)} (
                  {pct(lead - 100)}).{" "}
                  {drop === 0
                    ? "No investment fell below a previous high."
                    : (first === deepest
                        ? "That comparison also showed"
                        : deepest + " saw") +
                      " the biggest drop from a high (" +
                      pct(drop) +
                      ")."}
                </p>
                <section aria-busy={pending}>
                  <article>
                    <div className="toolbar">
                      {(["first", "second"] as const).map((key, i) => (
                        <div className="pick" key={key}>
                          <i
                            style={{
                              borderColor: colors[i],
                              borderTopStyle: i ? "dashed" : "solid",
                            }}
                          />
                          <select
                            aria-label={
                              i ? "Second industry" : "First industry"
                            }
                            value={current[key]}
                            onChange={(e) => change({ [key]: e.target.value })}
                          >
                            {Object.keys(names)
                              .filter((k) => k !== "Basket")
                              .map((k) => (
                                <option
                                  key={k}
                                  value={k}
                                  disabled={
                                    k === current[i ? "first" : "second"]
                                  }
                                >
                                  {names[k]}
                                </option>
                              ))}
                          </select>
                        </div>
                      ))}
                      <button
                        className="basket"
                        aria-pressed={current.basket}
                        onClick={() => change({ basket: !current.basket })}
                      >
                        <i />
                        Mixed basket
                      </button>
                      <button
                        className="push"
                        disabled={!history.length}
                        onClick={() => {
                          setQ({ ...history.at(-1)! });
                          setHistory(history.slice(0, -1));
                        }}
                      >
                        Undo
                      </button>
                      <button
                        onClick={() => {
                          setQ({ ...initial });
                          setHistory([]);
                        }}
                      >
                        ↺ Reset
                      </button>
                    </div>
                    {periods}
                    <Chart
                      result={result}
                      focus={focus}
                      zoom={(start, end) => change({ start, end })}
                    />
                    <footer>
                      {date(result.dates[1])} – {date(result.dates.at(-1)!)} ·{" "}
                      {result.sessions.toLocaleString("en-US")}{" "}
                      {result.sessions === 1 ? "session" : "sessions"}
                      <span>Drag to zoom · ← → inspect</span>
                    </footer>
                    {!t && (
                      <div className="reading">
                        <b>Reading the lines</b> &nbsp; The top chart tracks
                        what your starting 100 was worth. The bottom chart
                        measures the loss from the highest point reached so far.
                        For example, 120 falling to 108 is a 10% drop, even
                        though you’re still 8% above the start.
                      </div>
                    )}
                    {t && (
                      <p className="note">
                        {names[focus]} fell from{" "}
                        {t.growth[result.dates.indexOf(t.peak)].toFixed(2)} on{" "}
                        {date(t.peak)} to{" "}
                        {t.growth[result.dates.indexOf(t.trough)].toFixed(2)} on{" "}
                        {date(t.trough)}. This loss from a high is called a
                        drawdown.
                      </p>
                    )}
                  </article>
                  <aside>
                    <h2>Where 100 ended</h2>
                    {lines.map(([k, v], i) => (
                      <div className="item" key={k}>
                        <div className="row">
                          <b style={{ color: colors[i] }}>{names[k]}</b>
                          <span>{pct(v.return_pct)}</span>
                        </div>
                        <div className="value row">
                          {v.final.toFixed(2)}
                          <Spark track={v} color={colors[i]} />
                        </div>
                        <div className="row">
                          Biggest drop from a high{" "}
                          <span>{pct(v.max_drawdown_pct)}</span>
                        </div>
                        {v.trough ? (
                          <>
                            <div>
                              {date(v.peak)} → {date(v.trough)}
                            </div>
                            <div>
                              {v.recovery
                                ? "Back to that high on " + date(v.recovery)
                                : "Still below that high at period end"}
                            </div>
                            <button
                              aria-pressed={focus === k}
                              onClick={() => {
                                setFocus(focus === k ? "" : k);
                                if (innerWidth < 1000)
                                  document
                                    .querySelector(".graph")
                                    ?.scrollIntoView();
                              }}
                            >
                              {focus === k
                                ? "Clear highlight"
                                : "Show this drop"}
                            </button>
                          </>
                        ) : (
                          <div>No decline in this period</div>
                        )}
                      </div>
                    ))}
                  </aside>
                </section>
              </>
            )}
            <footer>
              {privateMode
                ? "Kenneth R. French Data Library · October 2026 vintage · 34 monthly checks unresolved"
                : "Generated weekdays · No market observations"}
              <span>
                Checked {new Date(result.source.validated).toLocaleString()}
              </span>
            </footer>
          </>
        )}
        {pending && <p role="status">Loading comparison…</p>}
      </main>
      <dialog ref={guide}>
        <h2>How to read these charts</h2>
        <p>
          Choose two industries. The mixed basket starts with 10% in each of ten
          industries. Holdings drift between monthly resets. Miniature lines
          show each path on its own scale. Use the main chart to compare values.
          Hide it by clicking its name.
        </p>
        <p>
          Each comparison starts at 100 just before the first selected session.
          A finish at 115 means a 15% gain. Falling from 120 to 108 is a 10%
          drawdown, even though 108 is above 100.
        </p>
        <p>
          Drag across a chart to start a new comparison. Zoom resets the
          starting value and high while preserving basket holdings. Dates snap
          inward to trading days. Recovery counts only through the selected end.
        </p>
        <p>
          Use the arrow keys to inspect dates, + to zoom and Undo to return.
          These historical comparisons exclude fees and taxes.
        </p>
        <button onClick={() => guide.current?.close()}>Close</button>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
