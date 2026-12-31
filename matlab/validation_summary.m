function V = validation_summary(root)
% FE against test for every validation tube. Limits come from the study plan and were fixed before any result.
if nargin < 1, root = fileparts(fileparts(mfilename('fullpath'))); end
LIM_MEAN = [0.90 1.10]; LIM_COV = 0.10; LIM_MODE = 0.80; NEED = struct('dented',6,'corroded',4,'both',2);
d = fullfile(root,'workbench','validation'); rows = {};
rd = @(f) jsondecode(fileread(f));
% dented tubes: test load given as a share of the squash load
T = readtable(fullfile(root,'validation','dented_models.csv'),'TextType','string');
for k = 1:height(T)
    f = fullfile(d,T.id(k)+"_rol.json"); if ~isfile(f), continue, end
    c = rd(f); if ~isfield(c,'final_over_peak'), continue, end
    m = NaN;   % one continuous analysis: dent, unload, compress
    if isfield(c,'shape') && isstruct(c.shape) && isfield(c.shape,'peak'), c.shape.end_ = lastshape(c.shape); end
    if isfield(c,'shape') && isfield(c.shape,'peak') && isfield(c.shape,'end_')
        p = c.shape.peak; e = c.shape.end_;
        m = abs(e.diameter_change_at_s_over_D) <= 0.5 && abs(e.diameter_change_mm) > abs(p.diameter_change_mm) && ...
            abs(e.bottom_line_move_mm) > abs(p.bottom_line_move_mm);
    end
    rows(end+1,:) = {T.id(k),"dented",extractBefore(T.id(k),"_"),T.Pu_over_Py_test(k),c.peak_over_Py,m,logical(c.ok)}; %#ok<*AGROW>
end
% Lehigh: compare in kN; Vo: each test against the model of its geometry
for f = dir(fullfile(d,'LEH_*.json'))'
    if contains(f.name,{'cfg','geom'}), continue, end
    r = rd(fullfile(d,f.name)); if ~isfield(r,'cases') || ~isfield(r.cases,'peak_kN'), continue, end
    c = r.cases(1); g = "corroded"; if c.case.dc==0, g = "intact reference"; end
    rows(end+1,:) = {string(r.cfg.tag),replace(g,"corroded","corroded, first check"),"LEH",r.cfg.Pu_test_kN,c.peak_kN,NaN,logical(c.ok)};
end
f = fullfile(d,'VO.json');
if isfile(f)
    r = rd(f); S = readtable(fullfile(root,'validation','vo2019.csv'),'TextType','string'); C = r.cases; if ~iscell(C), C = num2cell(C); end
    for k = find(S.use~="excluded")'
        id = sprintf('VO_t%d_z%d',round(10*S.t_remaining_mm(k)),S.patch_position_mm(k));
        for q = 1:numel(C)
            if strcmp(C{q}.id,id) && isfield(C{q},'peak_kN')
                g = "corroded"; if S.patch_position_mm(k)==0, g = "intact reference"; end
                rows(end+1,:) = {"VO_"+S.specimen(k),replace(g,"corroded","corroded, first check"),"VO",S.Pu_test_kN(k),C{q}.peak_kN,NaN,logical(C{q}.ok)};
            end
        end
    end
end
% Materials 2020 (main corroded check since 28 Dec, author approval after the first group failed): yield load by the fixed graphical rule
M = readtable(fullfile(root,'validation','materials2020.csv'),'TextType','string');
geo = struct('A',[165.2 600 40],'B',[267.4 920 60]);   % OD, length, half-wave, mm
for k = 1:height(M)
    ty = extractAfter(M.specimen(k),strlength(M.specimen(k))-1); G = geo.(ty); f = fullfile(d,"MAT_"+M.specimen(k)+"_curve.csv"); if ~isfile(f), continue, end
    Q = sortrows(readtable(f),'shortening_mm'); x = Q.shortening_mm; P = abs(Q.Rz_fixed_N)/1e3; L = G(2);
    i = find(x>0 & x<=0.0005*L+1e-9,1,'last'); k0 = P(i)/x(i); [pk,ip] = max(P);
    if x(ip) < 0.01*L, y = pk; else, a = interp1(x,P,0.005*L); b = interp1(x,P,0.01*L); s1 = (b-a)/(0.005*L); y = k0*(a-s1*0.005*L)/(k0-s1); end
    r = rd(fullfile(d,"MAT_"+ty+".json")); C = r.cases; if ~iscell(C), C = num2cell(C); end
    c = C{cellfun(@(q) strcmp(q.id,"MAT_"+M.specimen(k)),C)}; g = "intact reference"; m = NaN;
    if M.use(k)=="validation"
        g = "corroded"; s2 = lastshape(c.shape); z = s2.diameter_change_at_s_over_D*G(1)+L/2; top = c.case.Lc*G(1);
        if M.specimen(k)=="D4H20-C90B", R = rd(fullfile(d,'MAT_Bx_reread.json')); s3 = lastshape(R.shape); z = s3.z_mm; end   % longer run, used for the mode only
        m = double(z <= top+G(3));
    end
    rows(end+1,:) = {"MAT_"+M.specimen(k),g,"MAT",M.Pyield_test_kN(k),y,m,logical(c.ok)};
end
% TAP 143 tubes with a dent and general wall loss (rules of 28 Dec 2026 in docs/deviations.md)
B = readtable(fullfile(root,'validation','tap143_combined.csv'),'TextType','string','Delimiter',',');
for i = ["01","08"]
    f = fullfile(d,"TAP_"+i+".json"); if ~isfile(f), continue, end
    c = rd(f); if ~isfield(c,'final_over_peak'), continue, end
    m = NaN;
    if isfield(c,'shape')
        e = lastshape(c.shape); near = abs(e.diameter_change_at_s_over_D) <= 1;   % within one diameter of the dent
        if i == "01", m = double(near); else, m = double(~near && abs(e.bottom_line_move_mm) > abs(e.diameter_change_mm)); end
    end
    rows(end+1,:) = {"TAP_"+i,"both","TAP",B.Pmeas_over_Pyld_effective(double(B.specimen)==double(i)),c.peak_over_Py,m,logical(c.ok)};
end
if isempty(rows), disp('no validation results yet'); V = table; return, end
V = cell2table(rows,'VariableNames',{'id','group','source','test','fe','mode_match','run_ok'});
V.ratio = V.fe./V.test; V.error_pct = 100*(V.fe-V.test)./V.test;
writetable(V,fullfile(root,'validation','validation_results.csv')); disp(V)
for g = ["dented","corroded","corroded, first check","both"]
    q = V.group==g & V.run_ok; n = nnz(q); need = NEED.(extractBefore(g+",",",")); if n==0, fprintf('%s: 0 of %d needed\n',g,need); continue, end
    x = V.ratio(q); mu = mean(x); cv = std(x)/mu; if n==1, cv = NaN; end, mm = V.mode_match(q); s = mean(mm,'omitnan');
    pass = n>=need && mu>=LIM_MEAN(1) && mu<=LIM_MEAN(2) && cv<=LIM_COV && ~all(isnan(mm)) && s>=LIM_MODE;
    fprintf('%s: n=%d of %d needed, %d source(s), mean FE/test %.3f, COV %.3f, modes matched %.0f%% (%d not assessed) -> %s\n', ...
        g,n,need,numel(unique(V.source(q))),mu,cv,100*s,nnz(isnan(mm)),string(categorical(pass,[true false],{'PASS','NOT PASSED'})));
end
end

function s = lastshape(q)
% "end" is a reserved word in MATLAB, so jsondecode renames that field
if isfield(q,'xEnd'), s = q.xEnd; else, s = q.('end'); end
end
