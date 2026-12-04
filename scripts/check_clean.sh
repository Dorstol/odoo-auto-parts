#!/usr/bin/env bash
# Keeps the repo English-only outside translations and tests: fails on Cyrillic anywhere else.
# With a local, untracked list of strings (one per line, case-insensitive) in $FORBIDDEN_STRINGS
# (default: docs/superpowers/forbidden-strings.txt), it also fails on any of them.
# Scans every file git would commit (tracked + untracked, not ignored), including the XML inside .xlsx files.
set -euo pipefail
cd "$(dirname "$0")/.."

export FORBIDDEN_STRINGS="${FORBIDDEN_STRINGS:-docs/superpowers/forbidden-strings.txt}"

git ls-files -z --cached --others --exclude-standard | perl -CSD -0 -e '
use strict;
use warnings;

my $cyrillic = qr/[\x{0400}-\x{04FF}]+/;
# Translations and tests legitimately hold Russian/Ukrainian; utils.py maps Cyrillic look-alike letters.
my $cyrillic_allowed = qr{^odoo/addons/[^/]+/(?:i18n|tests)/|^odoo/addons/autoparts_base/utils\.py$};

my $forbidden;
if (!-f $ENV{FORBIDDEN_STRINGS}) {
    # Say so instead of passing silently: a missing list disables the private-strings half of the check.
    my $prefix = $ENV{GITHUB_ACTIONS} ? "::warning::" : "note: ";
    print STDERR "${prefix}$ENV{FORBIDDEN_STRINGS} not found, checking for Cyrillic only\n";
} else {
    open(my $fh, "<", $ENV{FORBIDDEN_STRINGS}) or die "$ENV{FORBIDDEN_STRINGS}: $!";
    local $/ = "\n";
    my @strings = grep { length } map { s/^\s+|\s+$//gr } <$fh>;
    $forbidden = join("|", map { quotemeta } @strings) if @strings;
}
my $hits = 0;

sub scan {
    my ($name, $fh, $allow_cyrillic) = @_;
    local $/ = "\n";
    while (my $line = <$fh>) {
        if (defined $forbidden && $line =~ /($forbidden)/i) { print "$name:$.: $1\n"; $hits++; }
        if (!$allow_cyrillic && $line =~ /($cyrillic)/) { print "$name:$.: cyrillic \"$1\"\n"; $hits++; }
    }
}

while (my $file = <STDIN>) {
    chomp $file;
    next unless -f $file;
    my $allow = $file =~ $cyrillic_allowed;
    if ($file =~ /\.xlsx$/) {
        open(my $fh, "-|", "unzip", "-p", $file) or die "unzip $file: $!";
        scan($file, $fh, $allow);
        close $fh;
    } elsif (-T $file) {
        open(my $fh, "<", $file) or die "$file: $!";
        scan($file, $fh, $allow);
        close $fh;
    }
}
exit($hits ? 1 : 0);
'
