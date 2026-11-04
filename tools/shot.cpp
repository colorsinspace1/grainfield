// Runs Strata's screen on the host for tools/screens.py: reads scripted steps
// "seconds record length decay dry speed page" and prints the frame after each, as JSON.
#include "../display.cpp"
#include <cmath>
#include <cstdio>

int main() {
    grainfield::DisplayState state = {};
    grainfield::display_reset(state);
    grainfield::Frame frame = {};
    double seconds, c[8];
    int page;
    std::printf("[");
    bool first = true;
    while (std::scanf("%lf %lf %lf %lf %lf %lf %lf %lf %lf %d", &seconds, &c[0], &c[1], &c[2], &c[3], &c[4], &c[5], &c[6], &c[7], &page) == 10) {
        const int frames = static_cast<int>(seconds * 60 + 0.5);
        for (int k = 0; k < (frames > 0 ? frames : 1); ++k) {
            opxy::draw::Input input = {};
            input.elapsed = seconds > 0 ? 17 : 0;
            input.track = 14;
            input.held_notes = opxy::draw::notes_unavailable;
            for (int i = 0; i < 8; ++i) input.slots[i] = static_cast<opxy::i32>(c[i] * 2147483647.0);
            for (int i = 0; i < 4; ++i) {
                input.shown[i] = static_cast<opxy::u8>(page ? i + 4 : i);
                input.parameters[i] = input.slots[input.shown[i]];
            }
            grainfield::display(state, input, frame);
        }
        if (!opxy::draw::valid(frame)) { std::fprintf(stderr, "invalid frame\n"); return 1; }
        std::printf("%s{\"nodes\":[", first ? "" : ",");
        first = false;
        for (unsigned i = 0; i < grainfield::Frame::node_count; ++i) {
            const auto& n = frame.nodes[i];
            std::printf("%s[%d,%d,%d,%d,%d,%u,%u]", i ? "," : "", n.x, n.y, n.scale, n.cos, n.sin, n.shade, static_cast<unsigned>(n.paint));
        }
        std::printf("],\"paths\":[");
        for (unsigned i = 0; i < grainfield::Frame::path_count; ++i) {
            std::printf("%s[", i ? "," : "");
            for (unsigned k = 0; k < grainfield::Frame::point_count; ++k)
                std::printf("%s[%d,%d]", k ? "," : "", frame.paths[i].points[k].x, frame.paths[i].points[k].y);
            std::printf("]");
        }
        std::printf("],\"texts\":[");
        for (unsigned i = 0; i < grainfield::Frame::text_count; ++i) {
            const auto& t = frame.texts[i];
            std::printf("%s[%d,%d,%d,\"%s\"]", i ? "," : "", t.x, t.y, t.scale, t.chars);
        }
        std::printf("]}");
    }
    std::printf("]\n");
    return 0;
}
