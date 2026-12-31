function [ok, elapsed, txt] = run_wb(journal, marker, timeout_s)
%RUN_WB Launch a Workbench journal in batch and wait for its result file.
%  ok is true only if the result file contains a line reading DONE.
%  Process exit is not used as evidence of success.
exe = 'C:\Program Files\ANSYS Inc\v261\Framework\bin\win64\runwb2.exe';
if isfile(marker), delete(marker); end
t0 = tic; ok = false; txt = '';
system(sprintf('start "" /B "%s" -B -R "%s"', exe, journal));
while toc(t0) < timeout_s
    pause(1);
    if isfile(marker)
        txt = fileread(marker);
        if ~isempty(regexp(txt, '(^|\n)DONE\s*$', 'once')), ok = true; break; end
    end
end
elapsed = toc(t0);
end
