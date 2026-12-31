% Rebuilds every table and figure from the stored solver results. No Ansys session is started. Usage: run_all, or run_all(48,0.02)
function run_all(mesh,u)
if nargin < 1, mesh = 48; end
if nargin < 2, u = 0.02; end          % band of the critical-separation rule: larger of 2% and the combined numerical uncertainty
validation_summary; fig_sequence; fig_validation
collect_production([24 48 72]); interaction(mesh,u); fig_results(mesh,u); fig_curves(mesh); fig_shape(mesh); fig_maps(mesh); fig_decision(mesh); fig_bow(mesh)
end
