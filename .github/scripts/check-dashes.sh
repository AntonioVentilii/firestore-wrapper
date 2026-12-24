#!/usr/bin/env bash
# The dash rule of the code standard (rule 14), run by ci.yml and by hand before a pull request:
# no em dash (U+2014), no en dash (U+2013) as a break between spaces.
set -euo pipefail

# -I skips binary files; the empty pattern lists every text file that is not empty, new ones too.
# The end of the line above is the space before a dash that starts a line.
found=$(git grep --untracked -zlI -e '' | xargs -0 perl -CSD -ne '
  print "$ARGV:$.: $_" if /\x{2014}|\s\x{2013}\s/ || ($. > 1 && /^\x{2013}\s/);
  close ARGV if eof;
' --)
if [ -n "$found" ]; then
  echo "$found"
  exit 1
fi
