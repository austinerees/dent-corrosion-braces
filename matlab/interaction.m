function [I,S] = interaction(mesh,u)
% Interaction measures and critical separation. Rule fixed 28 Dec 2026, before any production run:
%   critical separation = smallest tested gap g beyond which I_min stays within +/-u of 1, given as an interval (last gap outside, first gap inside).
%   u = larger of 2 percent and the combined numerical uncertainty. Flagged runs are kept in the table and marked.
if nargin < 2, u = 0.02; end
u = max(u,0.02); root = fileparts(fileparts(mfilename('fullpath'))); T = readtable(fullfile(root,'results','processed','master_results.csv'),'TextType','string'); T = T(T.mesh == mesh,:);
if any(isnan(T.peak_kN)), fprintf('left out, no peak load yet: %s\n',strjoin(T.id(isnan(T.peak_kN)),', ')); T = T(~isnan(T.peak_kN),:); end   % running or failed cases must never count as inside the band
c = jsondecode(fileread(fullfile(root,'config','baseline.json'))); D = pick(c,["OD_mm","D_mm"]); t = pick(c,["t_mm"]);
P0 = T.peak_kN(T.type == "intact"); assert(isscalar(P0),'one intact run needed'); I = table();
for i = find(T.type == "combined")'
  d = T(T.type == "dent" & T.dd_D == T.dd_D(i),:); p = T(T.type == "patch" & T.dc_t == T.dc_t(i) & T.s_D == T.s_D(i) & T.phi == T.phi(i) & T.Lc_D == T.Lc_D(i) & T.width == T.width(i),:);
  if height(d) ~= 1 || height(p) ~= 1, fprintf('no reference yet for %s\n',T.id(i)); continue, end
  Rd = d.peak_kN/P0; Rc = p.peak_kN/P0; R = T.peak_kN(i)/P0; gp = T.s_D(i)*D - (T.Lc_D(i)*D + [d.Ld25_mm d.Ld10_mm d.Ld50_mm])/2;
  if Rd <= Rc, w = "dent"; else, w = "patch"; end
  I = [I; table(T.id(i),T.dd_D(i),T.dc_t(i),T.s_D(i),T.phi(i),gp(1)/D,gp(1)/sqrt(D*t),gp(2)/D,gp(3)/D,Rd,Rc,R,R/min(Rd,Rc),R/(Rd*Rc),w,T.flag(i)+d.flag+p.flag,'VariableNames', ...
    {'id','dd_D','dc_t','s_D','phi','g_D','g_sqrtDt','g10_D','g50_D','R_d','R_c','R_dc','I_min','I_prod','worst_single','flag'})]; %#ok<AGROW>
end
S = table(); [G,k1,k2,k3] = findgroups(I.dd_D,I.dc_t,I.phi);
for j = 1:max(G)
  q = sortrows(I(G == j,:),'s_D'); out = abs(q.I_min-1) > u; n = height(q); last = find(out,1,'last');
  if isempty(last), a = NaN; b = q.g_D(1); note = "within +/-u at every tested gap"; elseif last == n, a = q.g_D(n); b = NaN; note = "not reached in the tested range"; else, a = q.g_D(last); b = q.g_D(last+1); note = "interval"; end
  if n < 5, note = "INCOMPLETE SERIES: " + note; end
  S = [S; table(k1(j),k2(j),k3(j),n,u,a,b,a*sqrt(D/t),b*sqrt(D/t),min(q.I_min),max(q.I_min),min(q.I_prod),max(q.I_prod),note,'VariableNames', ...
    {'dd_D','dc_t','phi','n','u','g_last_outside_D','g_first_inside_D','g_last_outside_sqrtDt','g_first_inside_sqrtDt','I_min_low','I_min_high','I_prod_low','I_prod_high','note'})]; %#ok<AGROW>
end
writetable(I,fullfile(root,'results','processed',sprintf('interaction_m%d.csv',mesh))); writetable(S,fullfile(root,'results','processed',sprintf('critical_separation_m%d.csv',mesh)));
end
function v = pick(c,n), v = NaN; for k = n, if isfield(c,k), v = c.(k); return, end, end, error('missing %s in baseline.json',n(1)); end
