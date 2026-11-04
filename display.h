#pragma once
#include <opxy/page_header.hpp>

namespace grainfield {
// Matches resources.display in definition.json: paths, points, nodes, texts,
// palette. tools/make_panel.py writes the artwork and names its nodes (panel.h).
using Frame = opxy::draw::Frame<4, 64, 106, 17, 11>;
// One grain on the scope: where it is, how long it lasts, how far along it is.
struct Mark { opxy::u16 x, life, age, size; };
// The screen follows the controls, as the effect does; it cannot hear the sound.
struct DisplayState {
    opxy::draw::PageHeader header;
    opxy::u32 scroll;           // the picture's drift, Q10 pixels
    opxy::u32 seen, last_freeze, armed;
    opxy::u32 scan;             // Freeze's scan, tenths of a degree, Q10
    opxy::u32 seed;             // where the next grain lands
    opxy::u32 clock;            // Q10 seconds, for the risers and the sparkles
    Mark grains[16];
};
}
