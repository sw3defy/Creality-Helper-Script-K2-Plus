#!/usr/bin/env python3
"""Read existing Klipper PSD exports. Never measure, change or apply shapers."""

import csv
import html
import io
import math
import os
import re
import stat
import time
import uuid

MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 8192
NAME = re.compile(r"(?:calibration_data_[xy]|resonances_[xy]|resonances_belts_[a-z0-9_-]+)_[a-zA-Z0-9_.-]+\.csv\Z", re.I)
REPORT_DIRECTORY = "stock-first-shaper-reports"


def _read_export(path):
    """Read a bounded, stable, root-owned regular file without following links."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or
                before.st_nlink != 1 or before.st_mode & 0o022 or before.st_size > MAX_BYTES):
            raise ValueError("The export has unsafe metadata.")
        data = bytearray()
        while len(data) <= MAX_BYTES:
            part = os.read(fd, min(65536, MAX_BYTES + 1 - len(data)))
            if not part:
                break
            data.extend(part)
        after = os.fstat(fd)
        if (len(data) > MAX_BYTES or
                (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) !=
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise ValueError("The export changed while it was read.")
        return data.decode("utf-8-sig")
    finally:
        os.close(fd)


def parse_psd(text):
    """Accept single-dataset Klipper calibration exports, including shaper columns."""
    rows = csv.reader(io.StringIO(text))
    header = next(rows, [])
    if header[:5] != ["freq", "psd_x", "psd_y", "psd_z", "psd_xyz"]:
        raise ValueError("Expected a single-dataset Klipper PSD export.")
    result = []
    for row in rows:
        if not row:
            continue
        if len(result) >= MAX_ROWS or len(row) < 5:
            raise ValueError("The PSD export is too large or incomplete.")
        try:
            values = tuple(float(value) for value in row[:5])
        except ValueError:
            raise ValueError("The PSD export contains invalid numbers.") from None
        if (not all(math.isfinite(value) and 0 <= value <= 1e30 for value in values)
                or values[0] > 1000 or result and values[0] <= result[-1][0]):
            raise ValueError("PSD values must be finite, nonnegative and frequency-ordered.")
        result.append(values)
    if len(result) < 3 or not any(row[4] > 0 for row in result):
        raise ValueError("The PSD export has insufficient measured power.")
    return result


def list_exports(directory="/tmp"):
    """List only native-named, safely readable candidates; validate on selection."""
    result = []
    for name in sorted(os.listdir(directory), reverse=True)[:4096]:
        if not NAME.fullmatch(name):
            continue
        path = os.path.join(directory, name)
        info = os.lstat(path)
        if (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
                and not info.st_mode & 0o022 and info.st_size <= MAX_BYTES):
            result.append(name)
    return result[:100]


def _impulses(kind, frequency, damping):
    # Standard ZV and ZVD impulse trains for an underdamped oscillator.
    df = math.sqrt(1 - damping * damping)
    k = math.exp(-damping * math.pi / df)
    half = 0.5 / (frequency * df)
    if kind == "ZV":
        weights, times = (1, k), (0, half)
    elif kind == "ZVD":
        weights, times = (1, 2 * k, k * k), (0, half, 2 * half)
    else:
        raise ValueError("Unsupported shaper.")
    total = sum(weights)
    return tuple((w / total, t) for w, t in zip(weights, times))


def _residual(frequency, damping, impulses):
    omega = 2 * math.pi * frequency
    damped = omega * math.sqrt(1 - damping * damping)
    end = impulses[-1][1]
    real = imag = 0.0
    for weight, when in impulses:
        delay = end - when
        amplitude = weight * math.exp(-damping * omega * delay)
        real += amplitude * math.cos(damped * delay)
        imag += amplitude * math.sin(damped * delay)
    return math.hypot(real, imag)


def analyze(rows, damping=0.1):
    """Compare modelled residual power; this is not Klipper's calibration fit."""
    if not 0 <= damping <= 0.3:
        raise ValueError("Damping must be between 0 and 0.3.")
    band = [(row[0], row[4]) for row in rows if 10 <= row[0] <= 150]
    if len(band) < 3:
        raise ValueError("At least three measured bins between 10 and 150 Hz are required.")
    # Trapezoidal frequency weights also support nonuniform exports.
    weighted = []
    for i, (freq, power) in enumerate(band):
        width = ((band[1][0] - freq) / 2 if i == 0 else
                 (freq - band[i - 1][0]) / 2 if i == len(band) - 1 else
                 (band[i + 1][0] - band[i - 1][0]) / 2)
        weighted.append((freq, power * width))
    total = sum(power for _, power in weighted)
    if total <= 0:
        raise ValueError("No measured power in the analysis band.")
    peak = max(band, key=lambda item: item[1])[0]
    comparisons = []
    for kind in ("ZV", "ZVD"):
        candidates = []
        for center in range(20, 121, 2):
            impulses = _impulses(kind, center, damping)
            residual = sum(power * _residual(freq, damping, impulses) ** 2
                           for freq, power in weighted) / total
            duration = impulses[-1][1]
            mean = sum(w * t for w, t in impulses)
            spread = math.sqrt(sum(w * (t - mean) ** 2 for w, t in impulses))
            candidates.append((residual, center, duration, spread))
        residual, center, duration, spread = min(candidates)
        comparisons.append({"type": kind, "frequency_hz": center,
                            "residual_power_fraction": residual,
                            "duration_ms": duration * 1000, "time_spread_ms": spread * 1000})
    return {"peak_hz": peak, "damping": damping, "comparisons": comparisons}


def _graph(rows):
    band = [r for r in rows if 10 <= r[0] <= 150]
    maximum = max(r[4] for r in band) or 1
    stride = max(1, len(band) // 600)
    points = " ".join("{:.1f},{:.1f}".format(40 + (r[0] - 10) * 4,
                     180 - r[4] / maximum * 150) for r in band[::stride])
    return ('<svg viewBox="0 0 640 215" role="img" aria-label="Measured PSD">'
            '<path d="M40 20 V180 H600" fill="none" stroke="#888"/>'
            '<polyline points="' + points + '" fill="none" stroke="#2679c7" stroke-width="2"/>'
            '<text x="40" y="200">10 Hz</text><text x="550" y="200">150 Hz</text>'
            '<text x="45" y="20">Relative power</text></svg>')


def compare(first, second):
    """Compare two existing spectra, including separately exported belt measurements."""
    def summary(rows):
        band = [(r[0], r[4]) for r in rows if 10 <= r[0] <= 150]
        if len(band) < 3:
            raise ValueError("Two spectra need at least three bins in the analysis band.")
        power = sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(band, band[1:]))
        moment = sum((b[0] - a[0]) * (a[0] * a[1] + b[0] * b[1]) / 2
                     for a, b in zip(band, band[1:]))
        return max(band, key=lambda row: row[1])[0], power, moment / power if power else None
    a, b = summary(first), summary(second)
    return {"peak_difference_hz": abs(a[0] - b[0]), "power_ratio": b[1] / a[1] if a[1] else None,
            "centroid_shift_hz": b[2] - a[2] if a[2] is not None and b[2] is not None else None}


def _comparison_graph(first, second):
    bands = [[r for r in rows if 10 <= r[0] <= 150] for rows in (first, second)]
    maximum = max((r[4] for band in bands for r in band), default=0) or 1
    curves = []
    for band, color in zip(bands, ("#2679c7", "#c46b21")):
        points = " ".join("{:.1f},{:.1f}".format(40 + (r[0] - 10) * 4,
                          180 - r[4] / maximum * 150) for r in band[::max(1, len(band) // 600)])
        curves.append('<polyline points="' + points + '" fill="none" stroke="' + color + '"/>')
    return ('<svg viewBox="0 0 640 215" role="img" aria-label="Two measured spectra">'
            '<path d="M40 20 V180 H600" fill="none" stroke="#888"/>' + "".join(curves) +
            '<text x="40" y="200">10 Hz</text><text x="550" y="200">150 Hz</text></svg>')


def render_report(exports):
    sections = []
    if len(exports) == 2:
        result = compare(exports[0][1], exports[1][1])
        ratio = ("unavailable" if result["power_ratio"] is None else
                 "{:.2f}".format(result["power_ratio"]))
        shift = ("unavailable" if result["centroid_shift_hz"] is None else
                 "{:+.1f} Hz".format(result["centroid_shift_hz"]))
        sections.append("<section><h2>Spectrum comparison</h2><p>Blue: " +
            html.escape(exports[0][0]) + "; orange: " + html.escape(exports[1][0]) +
            ". Peak difference: {:.1f} Hz. Integrated power ratio (orange/blue): {}.</p>".format(
                result["peak_difference_hz"], ratio) +
            "<p>Power-weighted frequency shift (orange minus blue): " + shift + ".</p>" +
            _comparison_graph(exports[0][1], exports[1][1]) + "</section>")
    for name, rows in exports:
        result = analyze(rows)
        items = "".join(
            "<li>{type} at {frequency_hz} Hz · modeled residual {residual_power_fraction:.1%}"
            " · duration {duration_ms:.1f} ms · time spread {time_spread_ms:.1f} ms</li>".format(**item)
            for item in result["comparisons"])
        sections.append("<section><h2>" + html.escape(name) + "</h2><p>Peak: {:.1f} Hz</p>".format(
            result["peak_hz"]) + _graph(rows) + "<ul>" + items + "</ul></section>")
    return ("<!doctype html><meta charset=utf-8><title>Input shaper analysis</title>"
            "<style>body{font:16px system-ui;max-width:760px;margin:2em auto;padding:1em}"
            "svg{width:100%;border:1px solid #ccc}section{margin:2em 0}</style>"
            "<h1>Input shaper analysis</h1><p>Existing measured PSD, 10–150 Hz. "
            "ZV/ZVD comparisons assume damping 0.1 and a linear oscillator. Residual power "
            "and time spread are model estimates, not Klipper's recommended settings or "
            "a measured smoothing limit. Review native calibration before changing settings.</p>"
            + "".join(sections))


def save_report(exports, parent):
    """Create a new private report; never overwrite existing reports or inputs."""
    content = render_report(exports).encode("utf-8")
    parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            os.mkdir(REPORT_DIRECTORY, 0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
        except FileExistsError:
            pass
        fd = os.open(REPORT_DIRECTORY, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
        try:
            info = os.fstat(fd)
            if info.st_uid != 0 or info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
                raise ValueError("The report directory is not private.")
            name = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + uuid.uuid4().hex + ".html"
            out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                          0o600, dir_fd=fd)
            with os.fdopen(out, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.close(parent_fd)
    return os.path.join(parent, REPORT_DIRECTORY, name)


def read_export(directory, name):
    if not NAME.fullmatch(name):
        raise ValueError("Invalid native export name.")
    return parse_psd(_read_export(os.path.join(directory, name)))
