// Zero-dependency C++17 XML DOM patcher for kpad-ios-fonts (OTA-resilient).
// Replicates scripts/patch_xmls.py 1:1 on-device at boot before bind-mounting.
// Usage: kpad_xml_patcher <hyper|miui|var> <input_xml> <output_xml>

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

constexpr const char *kSfFile = "SFProText-VF.ttf";
constexpr const char *kSfPs = "SFPro-Regular";
constexpr const char *kPfPs = "MiSansVF";

struct PfWeight {
    const char *weight;
    const char *slot;
};

constexpr PfWeight kPfStatic[] = {
    {"200", "PingFangSC-Thin.ttf"},
    {"300", "PingFangSC-Light.ttf"},
    {"400", "PingFangSC-Regular.ttf"},
    {"500", "PingFangSC-Medium.ttf"},
    {"600", "PingFangSC-Semibold.ttf"},
    {"700", "PingFangSC-Bold.ttf"},
    {"900", "PingFangSC-Heavy.ttf"},
};

struct LabelFam {
    const char *name;
    const char *weight;
    const char *slot;
};

constexpr LabelFam kLabelFamilies[] = {
    {"mipro-thin", "200", "PingFangSC-Thin.ttf"},
    {"mipro-extralight", "200", "PingFangSC-Thin.ttf"},
    {"mipro-light", "300", "PingFangSC-Light.ttf"},
    {"mipro-normal", "400", "PingFangSC-Regular.ttf"},
    {"mipro-regular", "400", "PingFangSC-Regular.ttf"},
    {"mipro-medium", "500", "PingFangSC-Medium.ttf"},
    {"mipro-demibold", "600", "PingFangSC-Semibold.ttf"},
    {"mipro-semibold", "600", "PingFangSC-Semibold.ttf"},
    {"mipro-bold", "700", "PingFangSC-Bold.ttf"},
    {"mipro-heavy", "900", "PingFangSC-Heavy.ttf"},
};

struct MonoWeight {
    const char *weight;
    const char *ps;
    const char *slot;
};

constexpr MonoWeight kMonoWeights[] = {
    {"400", "SFMono-Regular", "SFMono-Regular.otf"},
    {"500", "SFMono-Medium", "SFMono-Medium.otf"},
    {"600", "SFMono-Semibold", "SFMono-Semibold.otf"},
    {"700", "SFMono-Bold", "SFMono-Bold.otf"},
};

bool is_pf_slot(const std::string &s) {
    for (const auto &p : kPfStatic) {
        if (s == p.slot) return true;
    }
    return false;
}

std::string trim(const std::string &s) {
    size_t a = 0;
    while (a < s.size() && std::isspace(static_cast<unsigned char>(s[a]))) ++a;
    size_t b = s.size();
    while (b > a && std::isspace(static_cast<unsigned char>(s[b - 1]))) --b;
    return s.substr(a, b - a);
}

struct Attr {
    std::string key;
    std::string val;
};

struct Node {
    std::string tag;
    std::vector<Attr> attrs;
    std::string text;
    std::vector<std::unique_ptr<Node>> children;

    bool has_attr(const char *k) const {
        for (const auto &a : attrs) {
            if (a.key == k) return true;
        }
        return false;
    }

    std::string get_attr(const char *k) const {
        for (const auto &a : attrs) {
            if (a.key == k) return a.val;
        }
        return {};
    }

    void set_attr(const std::string &k, const std::string &v) {
        for (auto &a : attrs) {
            if (a.key == k) {
                a.val = v;
                return;
            }
        }
        attrs.push_back({k, v});
    }

    void remove_attr(const char *k) {
        attrs.erase(std::remove_if(attrs.begin(), attrs.end(),
                                   [k](const Attr &a) { return a.key == k; }),
                    attrs.end());
    }

    void remove_children_by_tag(const char *t) {
        children.erase(std::remove_if(children.begin(), children.end(),
                                      [t](const std::unique_ptr<Node> &c) { return c->tag == t; }),
                       children.end());
    }
};

class XmlParser {
public:
    explicit XmlParser(const std::string &src) : s_(src) {}

    std::unique_ptr<Node> parse() {
        skip_ws_and_misc();
        if (pos_ >= s_.size() || s_[pos_] != '<') return nullptr;
        return parse_element();
    }

private:
    const std::string &s_;
    size_t pos_ = 0;

    static bool is_name_char(char c) {
        return std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '-' || c == ':' || c == '.';
    }

    void skip_ws() {
        while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }

    void skip_ws_and_misc() {
        while (pos_ < s_.size()) {
            skip_ws();
            if (pos_ + 4 <= s_.size() && s_.compare(pos_, 4, "<!--") == 0) {
                size_t end = s_.find("-->", pos_ + 4);
                if (end == std::string::npos) {
                    pos_ = s_.size();
                    return;
                }
                pos_ = end + 3;
            } else if (pos_ + 2 <= s_.size() && s_.compare(pos_, 2, "<?") == 0) {
                size_t end = s_.find("?>", pos_ + 2);
                if (end == std::string::npos) {
                    pos_ = s_.size();
                    return;
                }
                pos_ = end + 2;
            } else {
                break;
            }
        }
    }

    std::string parse_name() {
        size_t start = pos_;
        while (pos_ < s_.size() && is_name_char(s_[pos_])) ++pos_;
        return s_.substr(start, pos_ - start);
    }

    std::unique_ptr<Node> parse_element() {
        if (pos_ >= s_.size() || s_[pos_] != '<') return nullptr;
        ++pos_;
        std::string tag = parse_name();
        if (tag.empty()) return nullptr;
        auto node = std::make_unique<Node>();
        node->tag = std::move(tag);

        while (pos_ < s_.size()) {
            skip_ws();
            if (pos_ + 1 < s_.size() && s_[pos_] == '/' && s_[pos_ + 1] == '>') {
                pos_ += 2;
                return node;
            }
            if (pos_ < s_.size() && s_[pos_] == '>') {
                ++pos_;
                break;
            }
            std::string k = parse_name();
            if (k.empty()) return nullptr;
            skip_ws();
            if (pos_ >= s_.size() || s_[pos_] != '=') return nullptr;
            ++pos_;
            skip_ws();
            if (pos_ >= s_.size() || (s_[pos_] != '"' && s_[pos_] != '\'')) return nullptr;
            char q = s_[pos_++];
            size_t vs = pos_;
            while (pos_ < s_.size() && s_[pos_] != q) ++pos_;
            if (pos_ >= s_.size()) return nullptr;
            std::string v = s_.substr(vs, pos_ - vs);
            ++pos_;
            node->attrs.push_back({std::move(k), std::move(v)});
        }

        while (pos_ < s_.size()) {
            if (s_[pos_] == '<') {
                if (pos_ + 4 <= s_.size() && s_.compare(pos_, 4, "<!--") == 0) {
                    size_t end = s_.find("-->", pos_ + 4);
                    if (end == std::string::npos) return nullptr;
                    pos_ = end + 3;
                    continue;
                }
                if (pos_ + 2 <= s_.size() && s_.compare(pos_, 2, "</") == 0) {
                    pos_ += 2;
                    std::string end_tag = parse_name();
                    skip_ws();
                    if (pos_ >= s_.size() || s_[pos_] != '>' || end_tag != node->tag) return nullptr;
                    ++pos_;
                    return node;
                }
                auto child = parse_element();
                if (!child) return nullptr;
                node->children.push_back(std::move(child));
            } else {
                size_t ts = pos_;
                while (pos_ < s_.size() && s_[pos_] != '<') ++pos_;
                std::string chunk = trim(s_.substr(ts, pos_ - ts));
                if (!chunk.empty()) {
                    if (!node->text.empty()) node->text += ' ';
                    node->text += chunk;
                }
            }
        }
        return nullptr;
    }
};

void write_escaped_attr(std::ostringstream &os, const std::string &v) {
    for (char c : v) {
        if (c == '&') os << "&amp;";
        else if (c == '"') os << "&quot;";
        else if (c == '<') os << "&lt;";
        else os << c;
    }
}

void write_escaped_text(std::ostringstream &os, const std::string &v) {
    for (char c : v) {
        if (c == '&') os << "&amp;";
        else if (c == '<') os << "&lt;";
        else if (c == '>') os << "&gt;";
        else os << c;
    }
}

void serialize_node(std::ostringstream &os, const Node &n, int depth) {
    for (int i = 0; i < depth; ++i) os << "    ";
    os << '<' << n.tag;
    for (const auto &a : n.attrs) {
        os << ' ' << a.key << "=\"";
        write_escaped_attr(os, a.val);
        os << '"';
    }
    if (n.children.empty() && n.text.empty()) {
        os << " />\n";
        return;
    }
    os << '>';
    if (n.children.empty()) {
        write_escaped_text(os, n.text);
        os << "</" << n.tag << ">\n";
        return;
    }
    if (!n.text.empty()) {
        write_escaped_text(os, n.text);
    }
    os << '\n';
    for (const auto &c : n.children) {
        serialize_node(os, *c, depth + 1);
    }
    for (int i = 0; i < depth; ++i) os << "    ";
    os << "</" << n.tag << ">\n";
}

// ---------------------------------------------------------------------------
// Patching logic (1:1 mirror of scripts/patch_xmls.py)
// ---------------------------------------------------------------------------

void set_vf(Node &font, const char *filename, const char *ps, bool keep_wdth = false) {
    font.text = filename;
    font.set_attr("postScriptName", ps);
    font.set_attr("supportedAxes", keep_wdth ? "wght,wdth,opsz" : "wght,opsz");
    font.remove_attr("index");
}

void replace_in_family(Node &family, const char *filename, const char *ps, bool keep_wdth = false) {
    for (auto &c : family.children) {
        if (c->tag == "font") set_vf(*c, filename, ps, keep_wdth);
    }
}

void global_replace(Node &root, const char *old_file, const char *new_file, const char *ps) {
    for (auto &fam : root.children) {
        if (fam->tag != "family") continue;
        for (auto &f : fam->children) {
            if (f->tag == "font" && trim(f->text) == old_file) {
                set_vf(*f, new_file, ps);
            }
        }
    }
}

Node *find_family(Node &root, const char *name, const char *lang = nullptr, const char *ctype = nullptr) {
    for (auto &c : root.children) {
        if (c->tag != "family") continue;
        if (name != nullptr && (!c->has_attr("name") || c->get_attr("name") != name)) continue;
        if (lang != nullptr && (!c->has_attr("lang") || c->get_attr("lang") != lang)) continue;
        if (ctype != nullptr && (!c->has_attr("customizationType") || c->get_attr("customizationType") != ctype)) continue;
        return c.get();
    }
    return nullptr;
}

int index_of(const Node &root, const Node *target) {
    for (size_t i = 0; i < root.children.size(); ++i) {
        if (root.children[i].get() == target) return static_cast<int>(i);
    }
    return -1;
}

Node *first_zh_hans(Node &root, const char *only_with_file = nullptr) {
    for (auto &c : root.children) {
        if (c->tag != "family") continue;
        std::string lang = c->get_attr("lang");
        if (lang.find("zh-Hans") == std::string::npos) continue;
        if (only_with_file != nullptr) {
            bool found = false;
            for (const auto &f : c->children) {
                if (f->tag == "font" && trim(f->text) == only_with_file) {
                    found = true;
                    break;
                }
            }
            if (!found) continue;
        }
        return c.get();
    }
    return nullptr;
}

void set_static_pf_family(Node &family) {
    family.remove_children_by_tag("font");
    for (const auto &p : kPfStatic) {
        auto f = std::make_unique<Node>();
        f->tag = "font";
        f->attrs = {{"weight", p.weight}, {"style", "normal"}, {"postScriptName", kPfPs}};
        f->text = p.slot;
        family.children.push_back(std::move(f));
    }
}

void insert_pf_family_before(Node &root, const Node *before) {
    auto fam = std::make_unique<Node>();
    fam->tag = "family";
    fam->attrs = {{"lang", "zh-Hans"}};
    set_static_pf_family(*fam);
    int idx = index_of(root, before);
    if (idx < 0) root.children.push_back(std::move(fam));
    else root.children.insert(root.children.begin() + idx, std::move(fam));
}

void ensure_misans_family(Node &root) {
    Node *fam = find_family(root, "MiSans");
    if (!fam) {
        auto nf = std::make_unique<Node>();
        nf->tag = "family";
        nf->attrs = {{"name", "MiSans"}};
        set_static_pf_family(*nf);
        Node *sans = find_family(root, "sans-serif");
        int idx = sans ? (index_of(root, sans) + 1) : static_cast<int>(root.children.size());
        root.children.insert(root.children.begin() + idx, std::move(nf));
    } else {
        set_static_pf_family(*fam);
    }
}

void ensure_misans_aliases(Node &root) {
    for (const char *aname : {"MiSans VF", "MiSansVF"}) {
        bool exists = false;
        for (const auto &c : root.children) {
            if (c->tag == "alias" && c->get_attr("name") == aname) {
                exists = true;
                break;
            }
        }
        if (!exists) {
            auto a = std::make_unique<Node>();
            a->tag = "alias";
            a->attrs = {{"name", aname}, {"to", "MiSans"}};
            root.children.push_back(std::move(a));
        }
    }
}

void ensure_label_families(Node &root) {
    for (const auto &lf : kLabelFamilies) {
        // Remove matching <alias> if present
        root.children.erase(
            std::remove_if(root.children.begin(), root.children.end(),
                           [&](const std::unique_ptr<Node> &c) {
                               return c->tag == "alias" && c->get_attr("name") == lf.name;
                           }),
            root.children.end());
        if (find_family(root, lf.name) != nullptr) continue;

        auto fam = std::make_unique<Node>();
        fam->tag = "family";
        fam->attrs = {{"name", lf.name}};
        auto font = std::make_unique<Node>();
        font->tag = "font";
        font->attrs = {{"weight", lf.weight}, {"style", "normal"}, {"postScriptName", kPfPs}};
        font->text = lf.slot;
        fam->children.push_back(std::move(font));

        Node *anchor = find_family(root, "MiSans");
        int idx = anchor ? (index_of(root, anchor) + 1) : static_cast<int>(root.children.size());
        root.children.insert(root.children.begin() + idx, std::move(fam));
    }
}

void ensure_monospace_sfmono(Node &root) {
    Node *mono = find_family(root, "monospace");
    if (!mono) return;
    mono->remove_children_by_tag("font");
    for (const auto &mw : kMonoWeights) {
        auto f = std::make_unique<Node>();
        f->tag = "font";
        f->attrs = {{"weight", mw.weight}, {"style", "normal"}, {"postScriptName", mw.ps}};
        f->text = mw.slot;
        mono->children.push_back(std::move(f));
    }
}

void normalize_axes(Node &root) {
    for (auto &fam : root.children) {
        if (fam->tag != "family") continue;
        bool is_condensed = (fam->get_attr("name") == "sans-serif-condensed");
        for (auto &f : fam->children) {
            if (f->tag != "font") continue;
            std::string filename = trim(f->text);
            std::string weight = f->get_attr("weight");
            if (filename == kSfFile) {
                f->set_attr("supportedAxes", "wght,wdth,opsz");
                f->children.erase(
                    std::remove_if(f->children.begin(), f->children.end(),
                                   [](const std::unique_ptr<Node> &ax) {
                                       if (ax->tag != "axis") return false;
                                       std::string t = ax->get_attr("tag");
                                       return t != "wght" && t != "wdth" && t != "opsz";
                                   }),
                    f->children.end());
                if (!weight.empty()) {
                    char *end = nullptr;
                    long val = std::strtol(weight.c_str(), &end, 10);
                    if (end != weight.c_str() && *end == '\0') {
                        std::string vstr = std::to_string(val);
                        bool has_wght = false;
                        for (auto &ax : f->children) {
                            if (ax->tag == "axis" && ax->get_attr("tag") == "wght") {
                                ax->set_attr("stylevalue", vstr);
                                has_wght = true;
                            }
                        }
                        if (!has_wght) {
                            auto ax = std::make_unique<Node>();
                            ax->tag = "axis";
                            ax->attrs = {{"tag", "wght"}, {"stylevalue", vstr}};
                            f->children.push_back(std::move(ax));
                        }
                    }
                }
                if (is_condensed) {
                    bool has_wdth = false;
                    for (const auto &ax : f->children) {
                        if (ax->tag == "axis" && ax->get_attr("tag") == "wdth") {
                            has_wdth = true;
                            break;
                        }
                    }
                    if (!has_wdth) {
                        auto ax = std::make_unique<Node>();
                        ax->tag = "axis";
                        ax->attrs = {{"tag", "wdth"}, {"stylevalue", "75"}};
                        f->children.push_back(std::move(ax));
                    }
                }
            } else if (is_pf_slot(filename)) {
                f->remove_attr("supportedAxes");
                f->remove_children_by_tag("axis");
            }
        }
    }
}

void patch_common(Node &root) {
    global_replace(root, "MiSansLatinVF.ttf", kSfFile, kSfPs);
    global_replace(root, "MiSansVF.ttf", kSfFile, kSfPs);
}

bool patch_hyper(Node &root) {
    patch_common(root);
    if (Node *sans = find_family(root, "sans-serif")) replace_in_family(*sans, kSfFile, kSfPs);
    if (Node *cond = find_family(root, "sans-serif-condensed")) replace_in_family(*cond, kSfFile, kSfPs, true);
    Node *zh = first_zh_hans(root, kSfFile);
    if (!zh) return false;
    set_static_pf_family(*zh);
    ensure_misans_family(root);
    ensure_misans_aliases(root);
    ensure_label_families(root);
    ensure_monospace_sfmono(root);
    normalize_axes(root);
    return true;
}

bool patch_miui(Node &root) {
    patch_common(root);
    if (Node *sans = find_family(root, "sans-serif")) replace_in_family(*sans, kSfFile, kSfPs);
    if (Node *cond = find_family(root, "sans-serif-condensed")) replace_in_family(*cond, kSfFile, kSfPs, true);
    Node *before = first_zh_hans(root);
    if (!before) return false;
    bool has_pf = false;
    for (const auto &f : before->children) {
        if (f->tag == "font" && is_pf_slot(trim(f->text))) {
            has_pf = true;
            break;
        }
    }
    if (!has_pf) insert_pf_family_before(root, before);
    ensure_misans_family(root);
    ensure_misans_aliases(root);
    ensure_label_families(root);
    ensure_monospace_sfmono(root);
    normalize_axes(root);
    return true;
}

bool patch_var(Node &root) {
    patch_common(root);
    if (Node *en = find_family(root, nullptr, "en", "new-locale-family")) replace_in_family(*en, kSfFile, kSfPs);
    if (Node *zh = find_family(root, nullptr, "zh-Hans", "new-locale-family")) set_static_pf_family(*zh);
    if (Node *fb = find_family(root, "misans-for-fallback")) replace_in_family(*fb, kSfFile, kSfPs);
    if (Node *miuiex = find_family(root, "miuiex")) {
        for (auto &f : miuiex->children) {
            if (f->tag != "font") continue;
            std::string w = f->get_attr("weight");
            long v = w.empty() ? 400 : std::strtol(w.c_str(), nullptr, 10);
            const char *slot = "PingFangSC-Heavy.ttf";
            if (v <= 250) slot = "PingFangSC-Thin.ttf";
            else if (v <= 350) slot = "PingFangSC-Light.ttf";
            else if (v <= 450) slot = "PingFangSC-Regular.ttf";
            else if (v <= 550) slot = "PingFangSC-Medium.ttf";
            else if (v <= 650) slot = "PingFangSC-Semibold.ttf";
            else if (v <= 750) slot = "PingFangSC-Bold.ttf";
            f->text = slot;
            f->set_attr("postScriptName", kPfPs);
            f->remove_attr("supportedAxes");
            f->remove_children_by_tag("axis");
        }
    }
    if (Node *ml = find_family(root, "miuiex-light")) {
        for (auto &f : ml->children) {
            if (f->tag != "font") continue;
            f->text = "PingFangSC-Light.ttf";
            f->set_attr("postScriptName", kPfPs);
            f->remove_attr("supportedAxes");
            f->remove_children_by_tag("axis");
        }
    }
    normalize_axes(root);
    return true;
}

void count_fonts(const Node &n, int &sf_cnt, int &pf_reg_cnt) {
    if (n.tag == "font") {
        std::string t = trim(n.text);
        if (t == kSfFile) ++sf_cnt;
        else if (t == "PingFangSC-Regular.ttf") ++pf_reg_cnt;
    }
    for (const auto &c : n.children) count_fonts(*c, sf_cnt, pf_reg_cnt);
}

}  // namespace

int main(int argc, char **argv) {
    if (argc != 4) {
        std::fprintf(stderr, "usage: %s <hyper|miui|var> <in.xml> <out.xml>\n", argv[0]);
        return 2;
    }
    const std::string mode = argv[1];
    std::ifstream ifs(argv[2], std::ios::binary);
    if (!ifs) return 3;
    std::ostringstream raw;
    raw << ifs.rdbuf();
    std::string input = raw.str();
    if (input.empty()) return 4;

    XmlParser parser(input);
    auto root = parser.parse();
    if (!root) return 5;

    bool ok = false;
    if (mode == "hyper") ok = patch_hyper(*root);
    else if (mode == "miui") ok = patch_miui(*root);
    else if (mode == "var") ok = patch_var(*root);
    else return 2;
    if (!ok) return 6;

    int sf_cnt = 0, pf_reg_cnt = 0;
    count_fonts(*root, sf_cnt, pf_reg_cnt);
    if (sf_cnt == 0 || ((mode == "hyper" || mode == "miui") && pf_reg_cnt == 0)) {
        return 7;
    }

    std::ostringstream out;
    out << "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n";
    serialize_node(out, *root, 0);
    std::string result = out.str();

    std::ofstream ofs(argv[3], std::ios::binary | std::ios::trunc);
    if (!ofs) return 8;
    ofs.write(result.data(), static_cast<std::streamsize>(result.size()));
    ofs.flush();
    return ofs.good() ? 0 : 9;
}
