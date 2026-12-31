function T = make_cases(root)
% Production case table, written before any interaction result was seen.
% Tier 1 (124 runs) and the 33-run minimum set. Distances are s/D from midspan.
if nargin < 1, root = fileparts(fileparts(mfilename('fullpath'))); end
S = [0 0.5 1 2 4]; PHI = [0 90 180]; DC = [0.3 0.5]; DD = [0.05 0.10 0.15];
row = {}; add = @(id,dd,dc,s,phi) {id,dd,dc,s,phi,1.0,90,40,0.8};
row(end+1,:) = add('INTACT',0,0,NaN,NaN);
for d = DD, row(end+1,:) = add(sprintf('D%02d',round(100*d)),d,0,NaN,NaN); end %#ok<*AGROW>
for d = [0 DD]
    for c = DC
        for s = S
            for p = PHI
                id = sprintf('D%02d_C%02d_S%03d_P%03d',round(100*d),round(100*c),round(100*s),p);
                row(end+1,:) = add(id,d,c,s,p);
            end
        end
    end
end
T = cell2table(row,'VariableNames',{'id','dd_over_D','dc_over_t','s_over_D','phi_deg','Lc_over_D','width_deg','D_over_t','slenderness'});
patch = T.dc_over_t > 0; dent = T.dd_over_D > 0;
T.type = repmat("intact",height(T),1); T.type(dent&~patch) = "dent"; T.type(~dent&patch) = "patch"; T.type(dent&patch) = "combined";
T.minimum_set = T.type=="intact" | (T.type=="dent" & T.dd_over_D<0.12) | ...
    (patch & T.dc_over_t==0.5 & T.phi_deg~=90 & T.dd_over_D<0.12);
% every combined case must have its patch-only partner and its dent-only partner
for k = find(T.type=="combined")'
    q = T.type=="patch" & T.dc_over_t==T.dc_over_t(k) & T.s_over_D==T.s_over_D(k) & T.phi_deg==T.phi_deg(k);
    assert(nnz(q)==1 && nnz(T.type=="dent" & T.dd_over_D==T.dd_over_D(k))==1, 'partner missing for %s', T.id{k});
    if T.minimum_set(k), assert(T.minimum_set(q),'partner of %s not in minimum set',T.id{k}); end
end
assert(height(T)==124 && nnz(T.minimum_set)==33 && numel(unique(T.id))==124,'unexpected run count');
writetable(T,fullfile(root,'config','cases.csv'));
fprintf('%d runs, %d in the minimum set\n',height(T),nnz(T.minimum_set)); disp(groupcounts(T,'type'));
end
