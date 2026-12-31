function fig_maps(mesh)
% Tube wall unrolled: axial stress at the peak load and equivalent plastic strain at the end, from the nodal text files written by field_mech.py.
% Values are the stored nodal results of Ansys Mechanical; triangles between nodes are filled by linear interpolation. Nothing is smoothed.
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'workbench','production'); F = fullfile(root,'figures','ansys');
C = {'D10','dent only'; 'D10_C50_S000_P000','{\its} = 0, dented side'; 'D10_C50_S200_P000','{\its} = 2{\itD}, dented side'; 'D10_C50_S200_P180','{\its} = 2{\itD}, opposite side'};
have = cellfun(@(q) isfile(fullfile(F,sprintf('%s_m%d_sz_peak_in.txt',q,mesh))),C(:,1)); fprintf('maps: %d of %d cases exported\n',nnz(have),numel(have)); C = C(have,:); n = size(C,1); f = style_fig(15.9,3+3.2*n); tl = tiledlayout(f,n,2,'TileSpacing','compact','Padding','compact'); D = 508;
for k = 1:n
  t = sprintf('%s_m%d',C{k,1},mesh); q = jsondecode(fileread(fullfile(P,[t '.json']))); c = q.cfg; N = readtable(fullfile(P,[t '_nodes.csv']));
  s = (1000*N.z - c.L_mm/2)/D; a = mod(N.angle_deg + 90,360) - 90;                       % dent at 0, opposite side at 180
  for j = 1:2
    if j == 1, v = field(F,t,'sz_peak',N.node)/1e6; lim = [-360 360]; else, v = field(F,t,'ep_end',N.node); lim = [0 .10]; end
    x = nexttile(tl); hold(x,'on'); ok = ~isnan(v) & s > -2.6 & s < 4.6; S = [s(ok); s(ok); s(ok)]; A = [a(ok)-360; a(ok); a(ok)+360]; V = [v(ok); v(ok); v(ok)]; u = A > -110 & A < 290;
    T = delaunay(S(u)*D, A(u)*pi/180*D/2); trisurf(T,S(u),A(u),zeros(nnz(u),1),V(u),'EdgeColor','none','FaceColor','interp','Parent',x); view(x,2);
    if isfield(c,'patch') && ~isempty(c.patch), p = c.patch; rectangle(x,'Position',[p.s-p.Lc/2 p.phi-p.width/2 p.Lc p.width],'EdgeColor','k','LineWidth',1); end
    plot(x,0,0,'kx','MarkerSize',5,'LineWidth',1); xlim(x,[-2.5 4.5]); ylim(x,[-90 270]); yticks(x,[-90 0 90 180 270]); clim(x,lim); if j == 1, colormap(x,bluered); else, colormap(x,parula(256)); end
    title(x,sprintf('(%c) %s',char('a'+2*(k-1)+j-1),C{k,2}),'FontWeight','normal'); if k == n, xlabel(x,'Distance from the dent, {\itz}/{\itD}'); end
    if j == 1, ylabel(x,'Angle (\circ)'); end
    if k == n, b = colorbar(x,'southoutside'); if j == 1, b.Label.String = 'Axial stress at peak load (MPa)'; else, b.Label.String = 'Equivalent plastic strain at the end'; end, end
    fprintf('%s %d: min %.4g max %.4g, %d nodes without a value\n',t,j,min(v),max(v),nnz(isnan(v)));
  end
end
save_fig(f,'fig_maps');
end
function v = field(F,t,nm,id)
% inner and outer half-wall share their nodes: mean for stress, larger value for plastic strain
v = nan(numel(id),1); I = []; X = [];
for w = ["in","out"], g = fullfile(F,sprintf('%s_%s_%s.txt',t,nm,w)); if isfile(g), M = readmatrix(g,'FileType','text','Delimiter','\t','NumHeaderLines',1); h = fgetl_first(g); u = 1; if contains(h,'(MPa)'), u = 1e6; elseif startsWith(nm,'sz'), assert(contains(h,'(Pa)'),'unknown unit: %s',h); end, I = [I; M(:,1)]; X = [X; u*M(:,end)]; end, end %#ok<AGROW>
assert(~isempty(I),'no nodal file for %s %s',t,nm); r = ~isnan(X) & ~isnan(I); I = I(r); X = X(r);
if startsWith(nm,'sz'), m = accumarray(I,X,[max([I;id]) 1],@mean,NaN); else, m = accumarray(I,X,[max([I;id]) 1],@max,NaN); end
v = m(id);
end
function c = bluered, x = linspace(0,1,128)'; c = [[.13+.87*x .30+.70*x .60+.40*x]; [1-.30*x 1-.90*x 1-.85*x]]; end
function h = fgetl_first(g), q = fopen(g); h = fgetl(q); fclose(q); end
