import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import {
  deleteTimeEntry,
  startTime,
  stopTime,
  timesheet,
  updateTimeEntry,
  type BlockOut,
  type EntryUpdate,
} from "@/api/generated";
import { unwrap } from "@/api/unwrap";
import {
  berlinTimeToIso,
  dayLabel,
  formatClock,
  formatDuration,
  formatLiveDuration,
  liveSeconds,
} from "@/timesheet-format";

type EditDraft = { id: number; day: string; start: string; end: string };

const TimeTracker = () => {
  const queryClient = useQueryClient();
  const sheet = useQuery({
    queryKey: ["timesheet"],
    queryFn: () => unwrap(timesheet({ throwOnError: true })),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["timesheet"] });

  const start = useMutation({
    mutationFn: () => unwrap(startTime({ throwOnError: true })),
    onSuccess: refresh,
  });
  const stop = useMutation({
    mutationFn: (id: number) => unwrap(stopTime({ path: { entry_id: id }, throwOnError: true })),
    onSuccess: refresh,
  });
  const update = useMutation({
    mutationFn: ({ id, body }: { id: number; body: EntryUpdate }) =>
      unwrap(updateTimeEntry({ path: { entry_id: id }, body, throwOnError: true })),
    onSuccess: () => {
      setEditing(null);
      return refresh();
    },
  });
  const remove = useMutation({
    mutationFn: (id: number) => unwrap(deleteTimeEntry({ path: { entry_id: id }, throwOnError: true })),
    onSuccess: refresh,
  });

  const data = sheet.data;
  const openBlock = data
    ? data.days.flatMap((day) => day.blocks).find((block) => block.id === data.open_entry_id)
    : undefined;

  const [editing, setEditing] = useState<EditDraft | null>(null);
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  const error =
    sheet.error ??
    start.error ??
    stop.error ??
    update.error ??
    remove.error ??
    null;

  if (sheet.isPending) {
    return <main className="p-8 text-sm text-neutral-500">Lade Zeiten …</main>;
  }
  if (!data) {
    return (
      <main className="p-8 text-sm text-red-600">
        {error instanceof Error ? error.message : "Die Zeiterfassung konnte nicht geladen werden."}
      </main>
    );
  }

  const beginEdit = (block: BlockOut) => {
    setEditing({
      id: block.id,
      day: block.entry_date,
      start: formatClock(block.started_at),
      end: block.ended_at ? formatClock(block.ended_at) : "",
    });
  };

  const saveEdit = () => {
    if (!editing) return;
    const body: EntryUpdate = { started_at: berlinTimeToIso(editing.day, editing.start) };
    if (editing.end !== "") {
      body.ended_at = berlinTimeToIso(editing.day, editing.end);
    }
    update.mutate({ id: editing.id, body });
  };

  const live = openBlock && mounted ? liveSeconds(openBlock.started_at, Date.now()) : null;

  return (
    <main className="mx-auto flex min-h-full max-w-2xl flex-col gap-6 p-4 pb-36">
      <header>
        <h1 className="text-2xl font-semibold">Zeiterfassung</h1>
        <p className="text-sm text-neutral-500">Arbeitszeit pro Tag bei Proteolutions</p>
      </header>

      <section className="grid grid-cols-3 gap-2 text-center">
        {[
          ["Heute", data.days.at(-1)?.total_seconds ?? 0],
          ["Diese Woche", data.week_total_seconds],
          ["Dieser Monat", data.month_total_seconds],
        ].map(([label, seconds]) => (
          <div key={label as string} className="rounded-xl border p-3">
            <p className="text-xs text-neutral-500">{label as string}</p>
            <p className="text-lg font-semibold">{formatDuration(seconds as number)}</p>
          </div>
        ))}
      </section>

      {error instanceof Error && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error.message}</p>
      )}

      <ol className="flex flex-col gap-4">
        {[...data.days].reverse().map((day) => (
          <li key={day.day} className="rounded-xl border p-3">
            <div className="flex items-baseline justify-between">
              <span className="font-medium">
                {dayLabel(day.day, data.today)}
                {day.day !== data.today && <span className="ml-2 text-xs text-neutral-400">{day.day}</span>}
              </span>
              <span className="font-semibold tabular-nums">{formatDuration(day.total_seconds)}</span>
            </div>
            {day.blocks.length > 0 && (
              <ul className="mt-2 flex flex-col gap-1">
                {day.blocks.map((block) => (
                  <li key={block.id}>
                    {editing?.id === block.id ? (
                      <div className="flex flex-wrap items-center gap-2 rounded-lg bg-neutral-50 p-2 text-sm">
                        <input
                          type="time"
                          value={editing.start}
                          onChange={(event) => setEditing({ ...editing, start: event.target.value })}
                          className="rounded border px-2 py-1"
                          aria-label="Startzeit"
                        />
                        <span>–</span>
                        <input
                          type="time"
                          value={editing.end}
                          onChange={(event) => setEditing({ ...editing, end: event.target.value })}
                          className="rounded border px-2 py-1"
                          aria-label="Endzeit"
                          disabled={block.ended_at === null}
                        />
                        <button
                          type="button"
                          onClick={saveEdit}
                          disabled={update.isPending}
                          className="rounded-lg bg-neutral-900 px-3 py-1 font-medium text-white disabled:opacity-50"
                        >
                          Speichern
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditing(null)}
                          className="px-2 py-1 text-neutral-500"
                        >
                          Abbrechen
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between rounded-lg border px-3 py-2 text-sm">
                        <span className="tabular-nums">
                          {formatClock(block.started_at)} – {block.ended_at ? formatClock(block.ended_at) : "läuft …"}
                          <span className="ml-2 text-neutral-500">{formatDuration(block.duration_seconds)}</span>
                        </span>
                        <span className="flex gap-3">
                          <button
                            type="button"
                            onClick={() => beginEdit(block)}
                            className="text-blue-600"
                          >
                            Bearbeiten
                          </button>
                          <button
                            type="button"
                            onClick={() => remove.mutate(block.id)}
                            disabled={remove.isPending}
                            className="text-red-600 disabled:opacity-50"
                          >
                            Löschen
                          </button>
                        </span>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>

      <div className="fixed inset-x-0 bottom-0 border-t bg-white p-4">
        <div className="mx-auto max-w-2xl">
          {openBlock ? (
            <>
              <p className="mb-2 text-center text-lg font-semibold tabular-nums">
                {live !== null ? formatLiveDuration(live) : formatDuration(openBlock.duration_seconds)}
              </p>
              <button
                type="button"
                onClick={() => stop.mutate(openBlock.id)}
                disabled={stop.isPending}
                className="w-full rounded-xl bg-red-600 py-4 text-lg font-semibold text-white disabled:opacity-50"
              >
                Zeit stoppen
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => start.mutate()}
              disabled={start.isPending}
              className="w-full rounded-xl bg-emerald-600 py-4 text-lg font-semibold text-white disabled:opacity-50"
            >
              Zeit starten
            </button>
          )}
        </div>
      </div>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: TimeTracker,
});
