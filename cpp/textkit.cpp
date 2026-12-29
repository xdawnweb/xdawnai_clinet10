// C++23 text toolkit for Xdawn AI (pybind11 module, always used from Python).
// C++23 features used: std::expected, std::string_view::contains.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <algorithm>
#include <expected>
#include <string>
#include <string_view>
#include <vector>

namespace py = pybind11;

static bool is_space(char c) {
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v';
}

// collapse runs of whitespace into one space and trim the ends
std::string clean_text(const std::string &s) {
    std::string out;
    out.reserve(s.size());
    bool pending = false;
    for (char c : s) {
        if (is_space(c)) {
            pending = !out.empty();
        } else {
            if (pending) out.push_back(' ');
            pending = false;
            out.push_back(c);
        }
    }
    return out;
}

// split into chunks of about `size` bytes with `overlap`, never cutting a UTF-8 character
std::vector<std::string> chunk_text(const std::string &s, size_t size, size_t overlap) {
    std::vector<std::string> out;
    if (size == 0) return out;
    if (overlap >= size) overlap = size / 4;
    size_t pos = 0;
    while (pos < s.size()) {
        size_t end = std::min(pos + size, s.size());
        while (end < s.size() && (static_cast<unsigned char>(s[end]) & 0xC0) == 0x80) --end;
        out.push_back(s.substr(pos, end - pos));
        if (end >= s.size()) break;
        size_t next = end > overlap ? end - overlap : end;
        while (next < s.size() && (static_cast<unsigned char>(s[next]) & 0xC0) == 0x80) ++next;
        pos = next > pos ? next : end;
    }
    return out;
}

// decode UTF-8; on error return the byte position of the problem (std::expected, C++23)
static std::expected<std::vector<char32_t>, size_t> decode_utf8(std::string_view s) {
    std::vector<char32_t> cps;
    cps.reserve(s.size());
    for (size_t i = 0; i < s.size();) {
        auto b = static_cast<unsigned char>(s[i]);
        int n = b < 0x80 ? 1 : (b >> 5) == 0x6 ? 2 : (b >> 4) == 0xE ? 3 : (b >> 3) == 0x1E ? 4 : 0;
        if (n == 0 || i + n > s.size()) return std::unexpected(i);
        char32_t cp = n == 1 ? b : b & (0xFF >> (n + 1));
        for (int k = 1; k < n; ++k) {
            auto c = static_cast<unsigned char>(s[i + k]);
            if ((c & 0xC0) != 0x80) return std::unexpected(i);
            cp = (cp << 6) | (c & 0x3F);
        }
        cps.push_back(cp);
        i += n;
    }
    return cps;
}

// number of characters (not bytes); raises ValueError for invalid UTF-8
size_t utf8_length(const std::string &s) {
    auto r = decode_utf8(s);
    if (!r) throw py::value_error("invalid UTF-8 at byte " + std::to_string(r.error()));
    return r->size();
}

// quick statistics used for the PDF header
py::dict analyze(const std::string &s) {
    auto r = decode_utf8(s);
    if (!r) throw py::value_error("invalid UTF-8 at byte " + std::to_string(r.error()));
    const auto &cps = *r;
    auto persian = std::ranges::count_if(cps, [](char32_t c) { return c >= 0x0600 && c <= 0x06FF; });
    size_t words = 0;
    bool in_word = false;
    for (char c : s) {
        bool sp = is_space(c);
        if (!sp && !in_word) ++words;
        in_word = !sp;
    }
    py::dict d;
    d["chars"] = cps.size();
    d["bytes"] = s.size();
    d["words"] = words;
    d["lines"] = std::ranges::count(s, '\n') + (s.empty() || s.back() == '\n' ? 0 : 1);
    d["persian_ratio"] = cps.empty() ? 0.0 : static_cast<double>(persian) / cps.size();
    return d;
}

PYBIND11_MODULE(textkit, m) {
    m.doc() = "Xdawn AI C++23 text toolkit";
    m.def("clean_text", &clean_text);
    m.def("chunk_text", &chunk_text, py::arg("text"), py::arg("size") = 6000, py::arg("overlap") = 300);
    m.def("utf8_length", &utf8_length);
    m.def("analyze", &analyze);
}
