function fig_shape(mesh)
% (a) lower line of the brace at the peak load, (b) loss of diameter along the brace at the end, (c) where the wall caves in, (d) shortening at the peak. From stored nodal results.
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'workbench','production'); D = 508; L = 10707.8279;
f = style_fig(15.9,12.2); for k = 1:4, a(k) = subplot(2,2,k,'Parent',f); hold(a(k),'on'); end %#ok<AGROW>
C = {'D10','dent only',[.5 .5 .5],'--'; 'D10_C50_S000_P000','{\its} = 0',[.84 .37 0],'-'; 'D10_C50_S200_P000','{\its} = 2{\itD}, dented side',[0 .45 .70],'-'; 'D10_C50_S400_P000','{\its} = 4{\itD}, dented side',[0 .62 .45],'-'; 'D10_C50_S200_P180','{\its} = 2{\itD}, opposite side',[.80 .47 .65],':'};
for k = 1:size(C,1)
  t = fullfile(P,sprintf('%s_m%d',C{k,1},mesh)); if ~isfile([t '_nodes.csv']) || ~isfile([t '_uy_end.txt']), continue, end
  N = readtable([t '_nodes.csv']); up = rd([t '_uy_peak.txt'],N.node); ue = rd([t '_uy_end.txt'],N.node);
  b = abs(abs(N.angle_deg)-180) < 1; c = abs(N.angle_deg) < 1; [zb,ib] = sort(N.z(b)); [zc,ic] = sort(N.z(c)); y = 1000*(N.y(b)+up(b)); y = y(ib)+247.65; db = ue(b); dc = ue(c); db = db(ib); dc = dc(ic);
  plot(a(1),(1000*zb-L/2)/D,y,C{k,4},'Color',C{k,3},'DisplayName',C{k,2});
  if numel(zb) == numel(zc), plot(a(2),(1000*zc-L/2)/D,1000*(db-dc),C{k,4},'Color',C{k,3},'HandleVisibility','off'); end
end
co = [0 .45 .70; .84 .37 0]; mk = 'os'; dd = {'D05','D10'}; nm = {'0.05{\itD}','0.10{\itD}'}; S = [0 .5 1 2 4]; ph = [0 180];
plot(a(3),[0 4],[0 4],'k:','DisplayName','at the patch');
for i = 1:2, for j = 1:2
  x = nan(1,5); w = x;
  for n = 1:5, g = fullfile(P,sprintf('%s_C50_S%03d_P%03d_m%d.json',dd{i},round(100*S(n)),ph(j),mesh)); if ~isfile(g), continue, end, q = jsondecode(fileread(g)); if ~isfield(q,'peak_kN') || ~isequal(q.ok,true), continue, end
    e = q.shape; if isfield(e,'xEnd'), e = e.xEnd; else, e = e.('end'); end, x(n) = e.diameter_change_at_s_over_D; w(n) = q.peak_shortening_mm; end
  if all(isnan(x)), continue, end
  fc = co(i,:); st = '-'; if j == 2, fc = [1 1 1]; st = '--'; end, sd = {'dented side','opposite side'};
  plot(a(3),S,x,[st mk(i)],'Color',co(i,:),'MarkerFaceColor',fc,'MarkerSize',4.5,'DisplayName',sprintf('%s, %s',nm{i},sd{j})); plot(a(4),S,w,[st mk(i)],'Color',co(i,:),'MarkerFaceColor',fc,'MarkerSize',4.5,'HandleVisibility','off');
end, end
xlabel(a(1),'Distance from the dent, {\itz}/{\itD}'); ylabel(a(1),'Lower line at peak load (mm)'); xlim(a(1),[-10.6 10.6]); xlabel(a(2),'Distance from the dent, {\itz}/{\itD}'); ylabel(a(2),'Loss of diameter at the end (mm)'); xlim(a(2),[-2 6]);
xlabel(a(3),'Patch distance {\its}/{\itD}'); ylabel(a(3),'Hollow that grows most, {\itz}/{\itD}'); xlabel(a(4),'Patch distance {\its}/{\itD}'); ylabel(a(4),'Shortening at the peak (mm)'); xlim(a(3),[-.15 4.15]); xlim(a(4),[-.15 4.15]); ylim(a(3),[-.4 6.4]);
pos = [.08 .60 .39 .34; .585 .60 .39 .34; .08 .09 .39 .34; .585 .09 .39 .34]; for k = 1:4, set(a(k),'Position',pos(k,:)); title(a(k),['(' char(96+k) ')'],'FontWeight','normal'); end
lg = legend(a(1),'Location','north','FontSize',7,'Box','off','NumColumns',2); ylim(a(1),[-110 45]); lg.ItemTokenSize = [16 8]; l2 = legend(a(3),'Location','northwest','FontSize',7,'Box','off'); l2.ItemTokenSize = [16 8]; save_fig(f,'fig_shape');
end
function v = rd(g,id), M = readmatrix(g,'FileType','text','Delimiter','\t','NumHeaderLines',1); v = nan(max([M(:,1);id]),1); v(M(:,1)) = M(:,end); v = v(id); end
