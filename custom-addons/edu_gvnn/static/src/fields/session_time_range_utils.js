/** @odoo-module **/

export function parseClock(value) {
    value = value.trim();
    if (value === "") return 0;
    // Compact 24h clock: 2030 -> 20:30, 830 -> 8:30. Keep the same validation.
    if (/^\d{3,4}$/.test(value)) {
        value = `${value.slice(0, -2)}:${value.slice(-2)}`;
    }
    const match = /^(\d{1,2}):(\d{2})(?:\s*(AM|PM))?$/i.exec(value);
    if (!match || Number(match[2]) > 59) {
        throw new Error("Invalid clock time");
    }
    let hour = Number(match[1]);
    if (match[3]) {
        if (hour < 1 || hour > 12) throw new Error("Invalid clock time");
        hour = hour % 12 + (match[3].toUpperCase() === "PM" ? 12 : 0);
    } else if (hour > 23) {
        throw new Error("Invalid clock time");
    }
    return hour + Number(match[2]) / 60;
}

export function formatClock(value) {
    const minutes = Math.round(Number(value || 0) * 60);
    if (!Number.isFinite(minutes) || minutes < 0 || minutes >= 1440) return "";
    return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

export function rangeMinutes(start, end) {
    return (Math.round(end * 60) - Math.round(start * 60) + 1440) % 1440;
}
