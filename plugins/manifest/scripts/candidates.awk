# Reads the paths of a tree's Markdown files and manifestdocs.yaml files. Prints
# each file that can be a feature, FOLDER/FOLDER.md, with a sort key that puts a
# folder before the folders inside it. outline.sh calls it.

{
    if ($0 == "manifestdocs.yaml") next
    if (sub(/\/manifestdocs\.yaml$/, "")) { other_tree[$0] = 1; next }
    paths[++count] = $0
}

# Files in decisions/, briefs/, and assets/ are never features, and a
# manifestdocs.yaml further down starts a separate tree.
function outside(folder,    parts, n, i, above) {
    n = split(folder, parts, "/")
    for (i = 1; i <= n; i++) {
        above = above (i > 1 ? "/" : "") parts[i]
        if (parts[i] ~ /^(decisions|briefs|assets)$/ || above in other_tree) return 1
    }
    return 0
}

END {
    for (i = 1; i <= count; i++) {
        n = split(paths[i], parts, "/")
        if (n < 2 || parts[n] != parts[n - 1] ".md") continue
        folder = substr(paths[i], 1, length(paths[i]) - length(parts[n]) - 1)
        if (outside(folder)) continue
        key = folder
        gsub(/\//, "\001", key)
        print key "\t" folder
    }
}
