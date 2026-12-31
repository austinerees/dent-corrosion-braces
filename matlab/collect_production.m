function T = collect_production(meshes)
% Reads every finished production run and writes results/processed/master_results.csv.
% Nothing is dropped: runs that failed or miss a quality rule are listed with their flag.
if nargin < 1, meshes = [24 48 72]; end
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'workbench','production');
C = readtable(fullfile(root,'config','cases.csv'),'TextType','string'); T = table();
for m = meshes
  ref = rd(fullfile(P,sprintf('REF_m%d.json',m)));
  if isempty(ref), ref = rd(fullfile(P,sprintf('MESH_m%d.json',m))); end   % mesh-study batch: intact brace and patch at s = 0 only
  rep = rd(fullfile(P,sprintf('REF2_m%d.json',m)));   % repeat of a patch-only case that did not converge (rule in docs/deviations.md)
  for i = 1:height(C)
    id = C.id(i); q = [];
    if C.dd_over_D(i) == 0
      if isempty(ref) || ~isfield(ref,'cases'), continue, end
      cs = ref.cases; if ~iscell(cs), cs = num2cell(cs); end
      for k = 1:numel(cs), if strcmp(cs{k}.id, id + "_m" + m), q = cs{k}; end, end
      if ~isempty(q) && ~isfield(q,'peak_kN') && ~isempty(rep)
        cs = rep.cases; if ~iscell(cs), cs = num2cell(cs); end
        for k = 1:numel(cs), if strcmp(cs{k}.id, id + "_m" + m), q = cs{k}; q.failed_solves = {1}; end, end   % the first, unconverged solve is counted
      end
      c = ref.cfg; dent = 0; bow = c.bow_mm; Ld = [0 0 0];
    else
      q = rd(fullfile(P,sprintf('%s_m%d.json',id,m))); if isempty(q), continue, end
      c = q.cfg; dent = g(q,'permanent_dent_mm'); bow = g(q,'total_bow_mm'); Ld = dentlength(fullfile(P,sprintf('%s_m%d_nodes.csv',id,m)),c);
    end
    if isempty(q), continue, end
    flag = strings(0);
    if ~(g(q,'final_over_peak') <= 0.9), flag(end+1) = "peak not passed by 10%"; end
    if ~(g(q,'force_balance_pct') <= 0.5), flag(end+1) = "force balance"; end
    if ~isfield(q,'ok') || ~isequal(q.ok,true), flag(end+1) = "run check failed"; end
    nf = 0; if isfield(q,'failed_solves'), nf = size(q.failed_solves,1); end
    st = NaN; if isfield(q,'stabilisation_pct'), st = max(q.stabilisation_pct); end
    T = [T; table(id,m,C.type(i),C.dd_over_D(i),C.dc_over_t(i),C.s_over_D(i),C.phi_deg(i),C.Lc_over_D(i),C.width_deg(i),g(q,'peak_kN'),g(q,'peak_shortening_mm'), ...
      g(q,'final_over_peak'),g(q,'force_balance_pct'),dent,bow,Ld(2),Ld(1),Ld(3),nf,st,strjoin(flag,"; "),'VariableNames', ...
      {'id','mesh','type','dd_D','dc_t','s_D','phi','Lc_D','width','peak_kN','peak_short_mm','final_over_peak','force_balance_pct','dent_mm','total_bow_mm','Ld25_mm','Ld10_mm','Ld50_mm','failed_solves','stab_pct','flag'})]; %#ok<AGROW>
  end
end
out = fullfile(root,'results','processed'); if ~isfolder(out), mkdir(out), end
writetable(T,fullfile(out,'master_results.csv')); fprintf('%d runs collected, %d flagged\n',height(T),nnz(T.flag ~= ""));
end
function r = rd(f), r = []; if isfile(f), r = jsondecode(fileread(f)); end, end
function v = g(q,n), v = NaN; if isfield(q,n) && ~isempty(q.(n)), v = q.(n); end, end
function Ld = dentlength(f,c)
% Dent length along the crown where the residual loss of diameter is at least 10, 25 and 50 percent of its largest value.
Ld = [NaN NaN NaN]; if ~isfile(f), return, end
N = readtable(f); t = sortrows(N(abs(N.angle_deg) < 1,:),'z'); b = sortrows(N(abs(abs(N.angle_deg)-180) < 1,:),'z');
if height(t) ~= height(b), return, end
d = 1000*(b.uy2 - t.uy2); z = 1000*t.z; [dm,k] = max(d); lev = [0.10 0.25 0.50];
for j = 1:3
  y = lev(j)*dm; a = k; while a > 1 && d(a) >= y, a = a-1; end
  e = k; while e < numel(d) && d(e) >= y, e = e+1; end
  if d(a) < y && d(e) < y, Ld(j) = (z(e) - (y-d(e))/(d(e-1)-d(e))*(z(e)-z(e-1))) - (z(a) + (y-d(a))/(d(a+1)-d(a))*(z(a+1)-z(a))); end
end
end
