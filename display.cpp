#include "display.h"
#include "panel.h"

// Grainfield's screen, in greys: a scope. The recording runs across the top,
// newest on the left, drifting right while it records (a picture of a recording,
// not the sound itself: the screen cannot hear it); a window marks where Time takes grains from, as wide as Size. Below, every grain is drawn as its own envelope: Size its width, Shape
// its slope, Density how many. Freeze stops the recording and locks it, and with
// Feedback the window scans; otherwise Feedback sends grains back up. Reverb lays
// a tail under the grains, sparkling past half. It follows the controls only.
namespace grainfield {
namespace {
using namespace opxy::draw;
using opxy::i32;
using opxy::u32;

inline i32 amount(i32 v) { return v <= 0 ? 0 : v >> 21; }      // Q31 to 0..1023

u32 next(u32& seed) {
    if (!seed) seed = 0x2545f491u;
    seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5;
    return seed;
}
// A smooth, repeatable height for the picture of the recording at pixel w (Q10):
// 1.2..14 px, Q10.
i32 height(u32 w) {
    const u32 cell = w >> 13, frac = (w >> 3) & 1023u;           // 8 px cells
    u32 a = cell * 2654435761u, b = (cell + 1u) * 2654435761u;
    a ^= a >> 15; b ^= b >> 15;
    const i32 ha = static_cast<i32>(a & 1023u), hb = static_cast<i32>(b & 1023u);
    const i32 h = ha + (hb - ha) * static_cast<i32>(frac) / 1024;            // 0..1023
    const i32 swell = 512 + sine(static_cast<i32>((w >> 10) * 7u % 3600u)) / 2;  // 0..1024
    return 1229 + h * swell / 1024 * 13;
}
}

void display_reset(DisplayState& state) {
    // A new visit to the page: the header starts over; the grains carry on.
    state.header.reset();
}

void display(DisplayState& state, const Input& input, Frame& frame) {
    const i32 dt = clamp(input.elapsed, 0, 102);
    const bool still = input.reduced_motion != 0;
    const i32 time = amount(input.slots[0]), density = amount(input.slots[1]);
    const i32 size = amount(input.slots[3]), shape = amount(input.slots[4]);
    const i32 feedback = amount(input.slots[6]), reverb = amount(input.slots[7]);
    if (!still) state.clock += static_cast<u32>(dt);

    // The header: page 1 Time, Density, Dry, Size; page 2 Shape, Freeze, Feedback, Reverb.
    const char* const titles[8] = {"Time", "Density", "Dry", "Size", "Shape", "Freeze", "Feedback", "Reverb"};
    char values[8][header_capacity] = {};
    for (u32 i = 0; i < 8; ++i) header_amount(values[i], header_capacity, input.slots[i]);
    if (input.slots[5] < 0x01000000) copy(values[5], header_capacity, "off");
    page_header(state.header, input, frame, titles, values, panel::bar0);

    // Freeze, as the effect hears it: only once switched on while it is running.
    const u32 freeze_on = input.slots[5] >= 0x01000000 ? 1u : 0u;
    if (!state.seen) {
        state.seen = 1;
        state.last_freeze = freeze_on;
        state.armed = 0;
    } else if (freeze_on != state.last_freeze) {
        state.last_freeze = freeze_on;
        state.armed = freeze_on;
    }
    const bool frozen = freeze_on && state.armed;

    // The recording: four outlines, newest on the left, drifting right while it
    // records and holding still when frozen.
    if (!frozen && !still) state.scroll += static_cast<u32>(30 * dt);
    for (u32 q = 0; q < 4; ++q) {
        Frame::path_type& outline = frame.paths[panel::wave0 + q];
        outline.key = state.scroll + 1u;
        for (u32 i = 0; i < 32; ++i) {
            const i32 x = -50 * unit + static_cast<i32>(i) * 100 * unit / 31;
            const u32 w = static_cast<u32>((100 * static_cast<i32>(q) + 50) * unit + x) - state.scroll;
            const i32 h = height(w);
            outline.points[i].x = x;
            outline.points[i].y = -h;
            outline.points[63 - i].x = x;
            outline.points[63 - i].y = h;
        }
        place(frame, panel::wave0 + q, (90 + 100 * static_cast<i32>(q)) * unit, 67 * unit, unit,
              frozen ? panel::shade_wave_frozen : panel::shade_wave, stroke);
    }

    // The Time window: left is now, right the oldest, as the knob turns; Size sets its width.
    const i32 width = 16 * unit + size * 80;                         // Q10 pixels
    const i32 travel = 400 * unit - width;
    i32 centre = 40 * unit + width / 2 + time * (travel / 1024);
    if (frozen && feedback) {
        // Feedback while frozen scans: 0.05 to 0.5 times a second, 5% to all of the way.
        if (!still) state.scan += static_cast<u32>(dt * (180 + feedback * 1620 / 1023));
        const i32 depth = 51 + feedback * 973 / 1023;                // of the half-travel, Q10
        centre += sine(static_cast<i32>((state.scan >> 10) % 3600u)) * depth / 1024 * (travel / 2 / 1024);
        centre = clamp(centre, 40 * unit + width / 2, 440 * unit - width / 2);
    } else if (!frozen) {
        state.scan = 0;
    }
    place(frame, panel::bracket0, centre - width / 2, 0, unit, panel::shade_solid, fill_and_stroke);
    place(frame, panel::bracket1, centre + width / 2, 0, unit, panel::shade_solid, fill_and_stroke);
    if (frozen) place(frame, panel::lock, 452 * unit, 62 * unit, unit, panel::shade_solid, fill_and_stroke);
    else hide(frame, panel::lock);
    text(frame, panel::frozen_text, 44 * unit, 44 * unit, unit, frozen ? "frozen" : "");

    // Grains: Density sets how many, Size how long and wide, Shape their slope.
    const u32 active = 3u + static_cast<u32>(density * 13 / 1023);
    const u32 variant = static_cast<u32>(((1023 - shape) * 4 + 511) / 1023);
    for (u32 slot = 0; slot < panel::slots; ++slot) {
        Mark& g = state.grains[slot];
        const u32 first = panel::grain0_0 + slot * panel::shapes;
        if (slot >= active) {
            for (u32 v = 0; v < panel::shapes; ++v) hide(frame, first + v);
            g.life = 0;
            continue;
        }
        if (!still) g.age = static_cast<opxy::u16>(g.age + dt);
        if (!g.life || g.age >= g.life) {
            const u32 r = next(state.seed);
            g.x = static_cast<opxy::u16>(84 + r % 312u);
            g.life = static_cast<opxy::u16>(150 + size * 900 / 1023 + (r >> 9) % 200u);
            g.size = static_cast<opxy::u16>(72 + (r >> 17) % 48u);           // percent
            // a new grain starts part-way through, so they don't all begin together
            g.age = static_cast<opxy::u16>(g.life ? (r >> 3) % (g.life / 4u + 1u) : 0);
        }
        const i32 scale = (512 + size * 614 / 1023) * g.size / 100;    // Q10, 0.37 .. 1.35
        const u32 shade = panel::shade_grey0 + static_cast<u32>(g.age) * 6u / g.life;
        for (u32 v = 0; v < panel::shapes; ++v) {
            if (v == variant) place(frame, first + v, static_cast<i32>(g.x) * unit, 194 * unit, scale, shade, stroke);
            else hide(frame, first + v);
        }
    }

    // Feedback (not frozen): small grains rising back up into the recording.
    const u32 risers = frozen ? 0u : static_cast<u32>((feedback * 4 + 1022) / 1023);
    for (u32 k = 0; k < panel::risers; ++k) {
        if (k >= risers) { hide(frame, panel::riser0 + k); continue; }
        const i32 t = static_cast<i32>((state.clock * 3 / 4 + k * 256u) % 1024u);         // 0..1023
        const i32 x = centre + (static_cast<i32>(k) * 2 - 3) * width / 8;
        const i32 y = 104 * unit - t * 14;                                              // up to the window
        place(frame, panel::riser0 + k, x, y, unit, panel::shade_grey1 + static_cast<u32>(t * 5 / 1024), stroke);
    }

    // Reverb: a tail under the grains; past half, sparkles above them.
    if (reverb) place(frame, panel::tail, 240 * unit, 194 * unit, 410 + reverb * 614 / 1023,
                      panel::shade_grey5 - static_cast<u32>(reverb * 3 / 1024), stroke);
    else hide(frame, panel::tail);
    const u32 sparks = reverb > 512 ? static_cast<u32>((reverb - 512) * 6 / 511) : 0u;
    for (u32 k = 0; k < panel::sparks; ++k) {
        const u32 cycle = (state.clock + k * 397u) / 700u;            // each moves on about every 0.7 s
        u32 h = (cycle * 31u + k) * 2654435761u;
        h ^= h >> 13;
        if (k >= sparks || (h & 3u) == 0) { hide(frame, panel::spark0 + k); continue; }
        place(frame, panel::spark0 + k, static_cast<i32>(80 + h % 320u) * unit,
              static_cast<i32>(114 + (h >> 9) % 30u) * unit, unit, panel::shade_grey0 + (h >> 20) % 3u, fill_and_stroke);
    }
}
}
