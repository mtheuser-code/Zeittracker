const BERLIN = "Europe/Berlin";

const clockFormat = new Intl.DateTimeFormat("de-DE", {
  timeZone: BERLIN,
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

const dayFormat = new Intl.DateTimeFormat("de-DE", {
  weekday: "short",
  day: "2-digit",
  month: "2-digit",
});

export const formatDuration = (totalSeconds: number): string => {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return `${hours}:${String(minutes).padStart(2, "0")} h`;
};

export const formatLiveDuration = (totalSeconds: number): string => {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  return `${hours}:${String(minutes).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
};

export const formatClock = (iso: string): string => clockFormat.format(new Date(iso));

export const dayLabel = (day: string, today: string): string => {
  if (day === today) {
    return "Heute";
  }
  const yesterday = new Date(`${today}T12:00:00Z`);
  yesterday.setUTCDate(yesterday.getUTCDate() - 1);
  if (day === yesterday.toISOString().slice(0, 10)) {
    return "Gestern";
  }
  return dayFormat.format(new Date(`${day}T12:00:00Z`));
};

const offsetMinutes = (at: Date): number => {
  const parts = new Intl.DateTimeFormat("de-DE", {
    timeZone: BERLIN,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).formatToParts(at);
  const value = (type: string): number => Number(parts.find((part) => part.type === type)?.value);
  const asUtc = Date.UTC(
    value("year"),
    value("month") - 1,
    value("day"),
    value("hour"),
    value("minute"),
    value("second"),
  );
  return (asUtc - at.getTime()) / 60000;
};

export const berlinTimeToIso = (day: string, time: string): string => {
  const [year, month, dayOfMonth] = day.split("-").map(Number);
  const [hour, minute] = time.split(":").map(Number);
  const guess = Date.UTC(
    year ?? 1970,
    (month ?? 1) - 1,
    dayOfMonth ?? 1,
    hour ?? 0,
    minute ?? 0,
  );
  const settled = new Date(guess - offsetMinutes(new Date(guess)) * 60000);
  return new Date(guess - offsetMinutes(settled) * 60000).toISOString();
};

export const liveSeconds = (startedAtIso: string, nowMs: number): number =>
  Math.max(0, Math.floor((nowMs - new Date(startedAtIso).getTime()) / 1000));
