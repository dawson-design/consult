#!/usr/bin/perl
# find-private.pl SNAPSHOT SOURCE CHECKOUT TERMS_FILE
#
# Prints each missing section and each private name in SNAPSHOT/draft.md, with
# its line and section. lib.sh runs it. Exit codes: 0 when it finds nothing, 1
# when it finds something, and another number when it couldn't check everything.
#
# It starts from the words in the draft and looks for them in SOURCE, so a large
# source repository costs one git grep. A word that is also in CHECKOUT, the
# Consult repository, is public already and passes.
use strict;
use warnings;
use Encode qw(decode encode FB_CROAK);

my @sections = ('Task', 'What went wrong', 'Example', 'Expected', 'Proposed change', 'Cause', 'Versions');

# The names in the address where the issue goes.
my %own_name = map { $_ => 1 } qw(github.com dawson-design consult);

# Standards and models that look like ticket numbers.
my $not_ticket = qr/^(?:UTF-(?:8|16|32)|SHA-(?:1|224|256|384|512)|AES-(?:128|192|256)|ISO-8601|RFC-\d{3,4}|GPT-\d{1,2})$/;

my $host_end = qr/(?:com|net|org|io|dev|co|app|ai|cloud|internal|intranet|local|corp|lan|edu|gov|uk|de|fr|eu|ca|au|jp)/;
my $address = qr{dawson-design/consult(?![\w-])|dawson-design(?![\w-])|github\.com(?![\w-])}i;
my $own_url = qr{^(?:https?://)?github\.com/dawson-design/consult(?:\.git)?(?:[/?#]\S*)?$}i;

$SIG{__WARN__} = sub { die @_ };
main();

sub main {
    my ($snapshot, $source, $checkout, $terms_file) = @ARGV;
    my $text = read_text("$snapshot/draft.md");
    my %allowed = map { squeeze($_) => 1 } lines(read_text("$snapshot/allowed-terms"));
    my @terms = -e $terms_file ? lines(read_text($terms_file)) : ();
    my $public = public_text($checkout);
    my $evidence = read_text("$snapshot/evidence.md");
    my $headings = join '|', @sections;
    my $masked = mask(mask($text, $address), qr/^## (?:$headings)[ \t]*$/m);

    my @found = (
        find_names($masked, $public, [repository_names($source)], \@terms),
        find_addresses($text, $public),
        find_paths($text, $public, source_paths($source), $evidence),
        find_identifiers($masked, $public, $source, $evidence, "$snapshot/patterns"),
    );
    my @problems = (
        find_missing_sections($text),
        grep { !$allowed{squeeze($_->{text})} } @found,
    );
    report($text, @problems);
    exit(@problems ? 1 : 0);
}

# --- Rules. Each returns a list of { kind, text, at }, where "at" is an offset.

sub find_missing_sections {
    my ($text) = @_;
    my @problems;
    push @problems, { kind => 'the first line must be "# Correction: " and a title', text => '', at => 0 }
        unless $text =~ /\A# Correction: \S[^\r\n]*\n/;

    my (%content, $section, $fence);
    for my $line (split /\n/, $text) {
        if ($line =~ /^\s*(```|~~~)/) {
            $fence = !defined $fence ? $1 : $fence eq $1 ? undef : $fence;
        } elsif (!defined $fence && $line =~ /^##\s+(.*?)\s*$/) {
            $section = $1;
            $content{$section} //= '';
            next;
        }
        $content{$section} .= "$line\n" if defined $section;
    }
    for my $name (@sections) {
        my $content = $content{$name} // '';
        $content =~ s/<!--.*?-->//gs;
        next if $content =~ /[\p{L}\p{N}]/;
        my $state = exists $content{$name} ? 'empty' : 'missing';
        push @problems, { kind => "section \"$name\" is $state", text => '', at => 0 };
    }
    return @problems;
}

# Names of the repository, and the user's own terms. A word of a name also counts
# alone, when it has five letters or more and Consult's files don't have it.
sub find_names {
    my ($text, $public, $repository_names, $terms) = @_;
    my @names = grep { !$own_name{lc $_} } @$repository_names;
    my @words = grep { /\p{L}{5}/ && !is_public($public, $_, 'any case') } map { split_words($_) } @names;
    return (
        map({ find_all($text, name_pattern($_), 'repository or host name') } @names),
        map({ find_all($text, name_pattern($_), 'word of a repository or host name') } @words),
        map({ find_all($text, name_pattern($_), 'term in private-terms') } grep { !$own_name{lc $_} } @$terms),
    );
}

sub find_addresses {
    my ($text, $public) = @_;
    my $end = qr/[^\s<>"'`()\[\]{}|]/;
    my @found = (
        find_all($text, qr{[a-z][a-z0-9+.-]*://$end+}i, 'URL'),
        find_all($text, qr{(?<![\w@/.:-])(?:[\w-]+\.)+$host_end(?![\w-])(?:[:/]$end*)?}i, 'URL'),
        find_all($text, qr/[\p{L}\p{N}._%+-]+@(?:[\p{L}\p{N}-]+\.)+\p{L}{2,}/, 'email address'),
        find_all($text, qr/(?<![\p{L}\p{N}])[A-Z][A-Z0-9]{1,9}-\d+(?!\w)/, 'ticket number'),
        find_all($text, qr/(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?!\w|\.\d)/, 'IP address'),
        find_all($text, qr{(?:/Users/|/home/|/root/|[A-Za-z]:[\\/]+Users[\\/]+|-Users-|-home-)[^\s/\\`"']+}, 'path in a home folder'),
    );
    # Consult's files name folders that every user has, such as ~/.claude/plugins.
    push @found, grep { !is_public($public, $_->{text}) }
        find_all($text, qr{(?:~|\$HOME|\$\{HOME\})/[^\s`"'()<>\[\],;|]+}, 'path in a home folder');
    my $home = decode('UTF-8', $ENV{HOME} // '');
    push @found, find_all($text, qr/\Q$home\E/, 'path in a home folder') if length $home > 1;
    $_->{text} =~ s/[.,;:!?*_]+$// for @found;
    return grep { !is_own_url($_) && !($_->{kind} eq 'ticket number' && $_->{text} =~ $not_ticket) } @found;
}

sub is_own_url {
    my ($match) = @_;
    return 0 if $match->{kind} ne 'URL' || $match->{text} =~ /\.\./;
    return $match->{text} =~ $own_url || lc $match->{text} eq 'github.com';
}

# Paths, and the names of files and folders. A name of one plain word, such as a
# folder called "billing", counts only inside a path or with an extension.
sub find_paths {
    my ($text, $public, $source_paths, $evidence) = @_;
    $text = mask_own_urls($text);
    my $paths = [@$source_paths, map { $_->{text} } find_path_words(mask_own_urls($evidence))];
    my (%name, %seen);
    for my $part (grep { !$seen{$_}++ } map { split m{/}, $_ } @$paths) {
        (my $without_extension = $part) =~ s/(?<=.)\.[^.]+$//;
        $name{lc $_} = 1 for $part, $without_extension;
    }

    my @found;
    for my $word (find_path_words($text)) {
        my ($path, $at) = ($word->{text}, $word->{at});
        my @parts = grep { length > 1 && $_ ne '..' } split m{/}, $path;
        for my $part (@parts) {
            push @found, { kind => 'file or folder name', text => $part, at => $at }
                if $name{lc $part} && !is_public($public, $part, 'any case');
        }
        my $joined = lc join '/', @parts;
        push @found, { kind => 'path', text => $path, at => $at }
            if @parts > 1 && !is_public($public, $joined, 'any case') && grep { index(lc "/$_/", "/$joined/") >= 0 } @$paths;
    }
    while ($text =~ /([\p{L}\p{N}_\$.-]+)/g) {
        my ($word, $at) = ($1, $-[1]);
        $word =~ s/[.-]+$//;
        next if $word !~ /\p{L}/ || split_words($word) < 2 || is_public($public, $word);
        push @found, { kind => 'file or folder name', text => $word, at => $at } if $name{lc $word};
    }
    push @found, map { find_all($text, qr/\Q$_\E/i, 'file or folder name') } grep { / / } keys %name;
    return @found;
}

# Words with a slash, without the line number that can follow a path.
sub find_path_words {
    my ($text) = @_;
    my @found = find_all($text, qr{[^\s`"'()<>\[\]{},;|*=]*[/\\][^\s`"'()<>\[\]{},;|*=]*}, 'path');
    for my $word (@found) {
        $word->{text} =~ s/[.:!?]+$//;
        $word->{text} =~ s/:\d+(?::\d+)?$//;
        $word->{text} =~ tr{\\}{/};
    }
    return @found;
}

# Names of two or more words that are in the source repository's files or in
# evidence.md, in any case, alone or inside a longer one: identifiers, words with
# hyphens or dots, and the scope of a package, such as "@scope" in "@scope/name".
sub find_identifiers {
    my ($text, $public, $source, $evidence, $pattern_file) = @_;
    my $word = qr/[\p{L}\p{N}_\$]+/;
    my @words = grep { !is_public($public, $_->{text}) } (
        grep({ $_->{text} =~ /[\p{L}\p{N}]_+[\p{L}\p{N}]|[\p{Ll}\p{N}]\p{Lu}|\p{Lu}{2}\p{Ll}{2}/ }
            find_all($text, qr/[\p{L}_\$][\p{L}\p{N}_\$]*/, 'identifier')),
        grep({ $_->{text} =~ /\p{L}{2}/ && $_->{text} !~ $not_ticket }
            find_all($text, qr/$word(?:-$word)+/, 'name with hyphens'),
            find_all($text, qr/$word(?:-$word)*(?:\.$word(?:-$word)*)+/, 'name with dots')),
        find_all($text, qr{(?<![\p{L}\p{N}_\$])\@$word(?:[.-]$word)*(?=/)}, 'package scope'),
    );
    return unless @words;

    open my $file, '>:encoding(UTF-8)', $pattern_file or die "Can't write $pattern_file: $!\n";
    print $file "$_->{text}\n" for @words;
    close $file or die "Can't write $pattern_file: $!\n";
    my $in_source = lc($evidence . "\n" . git_output($source, [0, 1],
        qw(grep --untracked --no-color --no-line-number --no-column -a -h -i -F -f), $pattern_file));
    return grep { index($in_source, lc $_->{text}) >= 0 } @words;
}

# --- What the draft is compared with

# The organization, repository, and host names in every remote, and the name of the
# repository's folder. For a worktree, that is the folder of the main one.
sub repository_names {
    my ($source) = @_;
    my @remotes = git_lines($source, [0], 'remote');
    my @urls = git_lines($source, [0, 1], 'config', '--get-regexp', '^remote\..*\.(url|pushurl)$');
    s/^\S+\s+// for @urls;
    push @urls, map { (git_lines($source, [0], 'remote', 'get-url', '--all', $_), git_lines($source, [0], 'remote', 'get-url', '--push', '--all', $_)) } @remotes;

    my %names;
    for my $url (@urls) {
        my ($host, $path);
        if ($url =~ m{^file://(.*)}i || $url =~ m{^([/.~].*)}) { $path = (split m{/}, $1)[-1] }
        elsif ($url =~ m{^[\w+.-]+://(?:[^/@]*@)?([^/:]+)(?::\d+)?/(.*)$}) { ($host, $path) = ($1, $2) }
        elsif ($url =~ m{^(?:[^/@:]+@)?([^/:]+):(.*)$}) { ($host, $path) = ($1, $2) }
        else { die "Can't read the names in the Git remote $url\n" }
        # Azure DevOps puts the fixed word _git before the repository.
        my @parts = grep { length && $_ ne '_git' } split m{/}, $path;
        die "Can't read the names in the Git remote $url\n" unless @parts;
        for (@parts) { s/\.git$//; $_ = decode_percent($_) }
        $names{$_} = 1 for @parts, defined $host ? $host : ();
    }
    my ($folder) = git_output($source, [0], 'worktree', 'list', '--porcelain') =~ m{\Aworktree .*?([^/\n]+)\n};
    die "Can't read the name of the folder of $source\n" unless defined $folder;
    $names{$folder =~ s/\.git$//r} = 1;
    return sort grep { length } keys %names;
}

sub decode_percent {
    my ($text) = @_;
    return decode('UTF-8', encode('UTF-8', $text) =~ s/%([0-9A-Fa-f]{2})/chr hex $1/ger);
}

sub source_paths {
    my ($source) = @_;
    # git grep skips the files that a sparse checkout leaves out.
    die "$source is a sparse checkout, so the check can't read all its files. Run: git sparse-checkout disable\n"
        if grep { /^S / } git_lines($source, [0], 'ls-files', '-t');
    return [git_records($source, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')];
}

# All of Consult's files and their paths, as one string.
sub public_text {
    my ($checkout) = @_;
    my @paths = git_records($checkout, 'ls-files', '-z');
    die "The Consult checkout has no files\n" unless @paths;
    my $text = join "\n", @paths, '';
    for my $path (@paths) {
        open my $file, '<:raw', encode('UTF-8', "$checkout/$path") or die "Can't read $checkout/$path: $!\n";
        local $/;
        my $content = <$file> // '';
        next if $content =~ /\0/;
        $text .= decode('UTF-8', $content) . "\n";
    }
    return { exact => $text, lower => lc $text };
}

sub is_public {
    my ($public, $word, $any_case) = @_;
    return $any_case
        ? $public->{lower} =~ /(?<![\p{L}\p{N}_])\Q${\ lc $word}\E(?![\p{L}\p{N}_])/
        : $public->{exact} =~ /(?<![\p{L}\p{N}_])\Q$word\E(?![\p{L}\p{N}_])/;
}

# --- Words and patterns

sub squeeze {
    my ($text) = @_;
    (my $squeezed = lc $text) =~ s/[^\p{L}\p{N}]+//g;
    return length $squeezed ? $squeezed : $text;
}

# "HTTPServer_nameTwo" gives HTTP, Server, name, Two.
sub split_words {
    my ($text) = @_;
    $text =~ s/(?<=[\p{Ll}\p{N}])(?=\p{Lu})|(?<=\p{Lu})(?=\p{Lu}\p{Ll})/ /g;
    return grep { length } split /[^\p{L}\p{N}]+/, $text;
}

# Matches the letters of a name, whatever is between them: "zorblet-tools" also
# matches "Zorblet Tools" and "ZorbletTools". It starts at a word's start or at a
# capital. A name under five letters also ends there, so "app" isn't in "apply".
sub name_pattern {
    my ($name) = @_;
    my $squeezed = squeeze($name);
    return qr/\Q$name\E/i if $squeezed !~ /[\p{L}\p{N}]/;
    my $letters = join '[^\p{L}\p{N}]*', map { quotemeta } split //, $squeezed;
    my $start = '(?-i:(?<!\p{L})|(?<=\p{Ll})(?=\p{Lu})|(?<=\p{Lu})(?=\p{Lu}\p{Ll}))';
    my $end = length $squeezed >= 5 ? '' : '(?-i:(?!\p{L})|(?<=\p{Ll})(?=\p{Lu})|(?<=\p{Lu})(?=\p{Lu}\p{Ll}))';
    return qr/$start$letters$end/i;
}

# Replaces each match with a letter that no name has, so offsets stay the same.
sub mask {
    my ($text, $pattern) = @_;
    $text =~ s/($pattern)/"\x{298}" x length $1/ge;
    return $text;
}

sub mask_own_urls {
    my ($text) = @_;
    return mask($text, qr{(?:https?://)?github\.com/dawson-design/consult[^\s<>"'`()\[\]{}|]*}i);
}

sub find_all {
    my ($text, $pattern, $kind) = @_;
    my @found;
    push @found, { kind => $kind, text => substr($text, $-[0], $+[0] - $-[0]), at => $-[0] } while $text =~ /$pattern/g;
    return @found;
}

# --- Reading and printing

sub lines { return grep { length } map { s/^\s+|\s+$//gr } split /\n/, $_[0] }

sub read_text {
    my ($path) = @_;
    open my $file, '<:raw', $path or die "Can't read $path: $!\n";
    local $/;
    my $bytes = <$file> // '';
    die "$path has a NUL character\n" if $bytes =~ /\0/;
    my $text = eval { decode('UTF-8', $bytes, FB_CROAK) };
    die "$path isn't UTF-8\n" unless defined $text;
    return $text;
}

# git_output FOLDER [EXIT_CODES] ARGUMENT...: dies on any other exit code.
sub git_output {
    my ($folder, $exit_codes, @arguments) = @_;
    open my $git, '-|', 'git', '-C', $folder, map { encode('UTF-8', $_) } @arguments or die "Can't run git: $!\n";
    local $/;
    my $output = <$git> // '';
    close $git;
    my $status = $?;
    die "git $arguments[0] failed in $folder\n" unless grep { $status == $_ << 8 } @$exit_codes;
    return decode('UTF-8', $output);
}

sub git_lines { my ($folder, $codes, @arguments) = @_; return split /\n/, git_output($folder, $codes, @arguments) }
sub git_records { my ($folder, @arguments) = @_; return split /\0/, git_output($folder, [0], @arguments) }

sub report {
    my ($text, @problems) = @_;
    binmode STDOUT, ':encoding(UTF-8)';
    my %seen;
    for my $problem (sort { $a->{at} <=> $b->{at} } @problems) {
        my $before = substr $text, 0, $problem->{at};
        my $line = 1 + ($before =~ tr/\n//);
        my ($section) = $before =~ /.*^##[ \t]+([^\n]*?)[ \t]*$/ms;
        my $place = $problem->{text} eq '' ? 'draft.md' : "draft.md:$line (" . ($section // 'title') . ')';
        (my $shown = $problem->{text}) =~ s/\s+/ /g;
        my $message = "$place: $problem->{kind}" . ($shown eq '' ? '' : ": $shown");
        print "$message\n" unless $seen{$message}++;
    }
}
