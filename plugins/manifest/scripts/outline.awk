# Reads the lines that candidates.awk prints, reads each feature's frontmatter,
# and prints the outline. outline.sh calls it with TREE (the tree's folder), TOP
# (the repository's folder), and LIMIT (the most bytes for
# the feature lines).

BEGIN {
    FS = "\t"
    tree = ENVIRON["TREE"]; top = ENVIRON["TOP"]; limit = ENVIRON["LIMIT"] + 0
    # Paths start at the repository, or without git, at a tree above the session.
    base = tree; prefix = ""
    if (tree != top && index(tree, top "/") == 1) {
        base = top; prefix = substr(tree, length(top) + 2) "/"
    }
    name = clean(yaml_value(tree "/manifestdocs.yaml", "name"), 80)
    has_root = add(name ".md", 0)
}

{
    level = has_root ? 1 : 0
    above = $2
    while (sub(/\/[^\/]*$/, "", above))
        if (above in level_of) { level = level_of[above] + 1; break }
    n = split($2, parts, "/")
    if (add($2 "/" parts[n] ".md", level)) level_of[$2] = level
}

END {
    print "Tree \"" name "\" in " clean(tree, 200) "/. Paths start at " clean(base, 200) "/."
    if (!count) { print "It has no features yet."; exit }
    deepest = deepest_that_fits()
    for (i = 1; i <= count; i++) {
        if (levels[i] > deepest) continue
        if (used + length(lines[i]) + 1 > limit) break
        used += length(lines[i]) + 1
        printed++
        print lines[i]
    }
    if (printed < count)
        print "This outline is cut: it shows " printed " of " count " features. To find the rest, search the tree's Markdown files for lines that start with \"id: fd-\"."
}

# Adds the feature in a file. Returns 0 when the file isn't a feature: its ID
# doesn't start with "fd-".
function add(path, level,    line) {
    if (!read_frontmatter(tree "/" path) || field["id"] !~ /^fd-/) return 0
    line = sprintf("%" (level * 2) "s", "") "- " clean(field["title"], 100) \
        " (" clean(field["id"], 20) ", " (field["status"] == "" ? "no status" : clean(field["status"], 20)) ") " clean(prefix path, 300)
    lines[++count] = line
    levels[count] = level
    size[level] += length(line) + 1
    if (level > max_level) max_level = level
    return 1
}

# The deepest level whose lines, with all the levels above it, fit the limit.
function deepest_that_fits(    level, total) {
    for (level = 0; level <= max_level; level++) {
        total += size[level]
        if (total > limit) return level > has_root ? level - 1 : level
    }
    return max_level
}

function read_frontmatter(file,    line, n, key) {
    field["id"] = field["title"] = field["status"] = ""
    while (n < 60 && (getline line < file) > 0) {
        sub(/\r$/, "", line)
        if (++n == 1) { if (line != "---") break; else continue }
        if (line == "---") { close(file); return 1 }
        if (match(line, /^[a-z_]+:/)) {
            key = substr(line, 1, RLENGTH - 1)
            if (key in field) field[key] = scalar(substr(line, RLENGTH + 1))
        }
    }
    close(file)
    return 0
}

function yaml_value(file, key,    line, value) {
    while ((getline line < file) > 0)
        if (index(line, key ":") == 1) { value = scalar(substr(line, length(key) + 2)); break }
    close(file)
    return value
}

# The text of a one-line YAML value: double-quoted, single-quoted, or plain.
function scalar(text) {
    gsub(/^[ \t]+|[ \t\r]+$/, "", text)
    if (text ~ /^"/) {
        if (!match(text, /^"([^"\\]|\\.)*"/)) return text
        text = substr(text, 2, RLENGTH - 2)
        gsub(/\\\\/, "\001", text)
        gsub(/\\"/, "\"", text)
        gsub(/\\[nrt]/, " ", text)
        gsub(/\001/, "\\", text)
        return text
    }
    if (text ~ /^'/) {
        if (!match(text, /^'([^']|'')*'/)) return text
        text = substr(text, 2, RLENGTH - 2)
        gsub(/''/, "'", text)
        return text
    }
    sub(/[ \t]+#.*$/, "", text)
    return text
}

# One line of printable text, cut to max bytes without splitting a character.
function clean(text, max) {
    gsub(/[\001-\037\177]+/, " ", text)
    if (length(text) <= max) return text
    text = substr(text, 1, max)
    sub(/[\300-\377][\200-\277]*$/, "", text)
    return text "..."
}
