# Reads relative paths, and prints the ones that aren't in a repository inside the
# folder. A path that ends in /.git marks such a repository. outline.sh calls it.

{
    if ($0 == ".git") next
    if (sub(/\/\.git$/, "")) { repository[$0] = 1; next }
    paths[++count] = $0
}

function in_repository(path) {
    while (sub(/\/[^\/]*$/, "", path))
        if (path in repository) return 1
    return 0
}

END {
    for (i = 1; i <= count; i++)
        if (!in_repository(paths[i])) print paths[i]
}
