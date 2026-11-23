-- Anlab: starts the local film lab and opens it in the browser.
-- Built into "Anlab.app" by scripts/setup.sh.

on run
	set appPath to POSIX path of (path to me)
	set appFolder to do shell script "dirname " & quoted form of appPath
	set output to do shell script "cd " & quoted form of appFolder & " && sh scripts/anlab.sh 2>&1"
	if output is not "" then display dialog output with title "Anlab" buttons {"OK"} default button "OK"
end run
