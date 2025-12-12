import React from "react";

type ProgressSnapshot = {
  player_id: string | number;
  injury: {
    probability: number;
    level: string;
  };
  technical: {
    class: string;
    probabilities: number[];
  };
  tactical: {
    class: string;
    probabilities: number[];
  };
  psychological: {
    class: string;
    probabilities: number[];
  };
};

type ProgressHistoryPoint = {
  date: string;
  injury_probability: number;
  technical_index: number;
  tactical_index: number;
  psychological_index: number;
};

type ProgressHistory = {
  player_id: string | number;
  days: number;
  history: ProgressHistoryPoint[];
};

async function fetchSnapshot(playerId: string): Promise<ProgressSnapshot> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "";
  const res = await fetch(`${baseUrl}/api/v1/ml/player-progress/${playerId}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error("Failed to fetch snapshot");
  }
  return res.json();
}

async function fetchHistory(playerId: string): Promise<ProgressHistory> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "";
  const res = await fetch(
    `${baseUrl}/api/v1/ml/player-progress/history/${playerId}?days=60`,
    {
      cache: "no-store",
    },
  );
  if (!res.ok) {
    throw new Error("Failed to fetch history");
  }
  return res.json();
}

function levelColor(level: string): string {
  switch (level) {
    case "green":
      return "bg-green-500 text-white";
    case "yellow":
      return "bg-yellow-400 text-black";
    case "red":
      return "bg-red-500 text-white";
    default:
      return "bg-gray-300 text-gray-900";
  }
}

function trendColor(trend: string): string {
  if (trend === "improving") return "text-green-600";
  if (trend === "worsening") return "text-red-600";
  return "text-gray-700";
}

const formatPercent = (value: number) => `${(value * 100).toFixed(1)}%`;

type ChartProps = {
  history: ProgressHistoryPoint[];
  field: "technical_index" | "tactical_index" | "psychological_index";
  label: string;
};

function SimpleLineChart({ history, field, label }: ChartProps) {
  const width = 300;
  const height = 130;
  const padding = 10;

  if (!history.length) {
    return (
      <div className="border rounded-xl p-4">
        <p className="text-sm text-gray-500">No data available</p>
      </div>
    );
  }

  const values = history.map((h) => h[field]);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = values.map((v, i) => {
    const x =
      padding + (i / Math.max(1, values.length - 1)) * (width - 2 * padding);
    const y =
      height - padding - ((v - min) / range) * (height - 2 * padding);
    return { x, y };
  });

  const pathD = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`)
    .join(" ");

  return (
    <div className="border rounded-xl p-4 bg-white shadow-sm">
      <h3 className="text-sm font-semibold mb-2">{label}</h3>
      <svg width={width} height={height} className="w-full h-36 text-blue-500">
        <path d={pathD} fill="none" stroke="currentColor" strokeWidth={2} />
      </svg>
    </div>
  );
}

type PageProps = {
  params: { id: string };
};

export default async function PlayerProgressPage({ params }: PageProps) {
  const playerId = params.id;

  let snapshot: ProgressSnapshot | null = null;
  let history: ProgressHistory | null = null;
  let error: string | null = null;

  try {
    [snapshot, history] = await Promise.all([
      fetchSnapshot(playerId),
      fetchHistory(playerId),
    ]);
  } catch (e: any) {
    error = e?.message ?? "Unknown error";
  }

  if (error) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold mb-4">
          Player {playerId} — Progress
        </h1>
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">
          Error loading data: {error}
        </div>
      </div>
    );
  }

  if (!snapshot || !history) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold mb-4">
          Player {playerId} — Progress
        </h1>
        <p className="text-gray-500">Loading...</p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <header className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            Player {snapshot.player_id} — Progress Dashboard
          </h1>
          <p className="text-sm text-gray-500">
            Injury risk + technical, tactical and psychological progress
          </p>
        </div>
        {history.history.length > 0 ? (
          <p className="text-sm text-gray-500">
            Updated {history.history[history.history.length - 1]?.date}
          </p>
        ) : null}
      </header>

      <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="border rounded-xl p-4 bg-white shadow-sm">
          <h2 className="text-sm font-semibold mb-2">Injury risk</h2>
          <div
            className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${levelColor(snapshot.injury.level)}`}
          >
            {snapshot.injury.level.toUpperCase()}
          </div>
          <p className="mt-2 text-sm text-gray-600">
            Probability: {(snapshot.injury.probability * 100).toFixed(1)}%
          </p>
        </div>
        {[
          { title: "Technical", data: snapshot.technical },
          { title: "Tactical", data: snapshot.tactical },
          { title: "Psychological", data: snapshot.psychological },
        ].map((block) => (
          <div key={block.title} className="border rounded-xl p-4 bg-white shadow-sm">
            <h2 className="text-sm font-semibold mb-2">{block.title}</h2>
            <p className={`text-sm font-medium capitalize ${trendColor(block.data.class)}`}>
              {block.data.class || "stable"}
            </p>
            <p className="mt-2 text-xs text-gray-500">
              Confidence: {formatPercent(Math.max(...block.data.probabilities ?? [0]))}
            </p>
          </div>
        ))}
      </section>

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">
            Progress over time (last {history.days} days)
          </h2>
          <span className="text-xs text-gray-500">
            Showing {history.history.length} points
          </span>
        </div>
        {history.history.length === 0 ? (
          <div className="rounded-xl border border-dashed border-gray-300 p-6 text-center text-sm text-gray-500 bg-gray-50">
            No progress history available yet.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <SimpleLineChart
              history={history.history}
              field="technical_index"
              label="Technical index"
            />
            <SimpleLineChart
              history={history.history}
              field="tactical_index"
              label="Tactical index"
            />
            <SimpleLineChart
              history={history.history}
              field="psychological_index"
              label="Psychological index"
            />
          </div>
        )}
      </section>
    </div>
  );
}

