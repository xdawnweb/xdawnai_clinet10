// C++ text toolkit: fast cleaning and chunking (pybind11)
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <string>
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

PYBIND11_MODULE(textkit, m) {
    m.doc() = "Xdawn AI C++ text toolkit";
    m.def("clean_text", &clean_text);
    m.def("chunk_text", &chunk_text, py::arg("text"), py::arg("size") = 6000, py::arg("overlap") = 300);
}
