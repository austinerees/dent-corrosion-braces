function fig_results(mesh,u)
% Figures of the separation study from results/processed and the load-shortening curves
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'results','processed'); I = readtable(fullfile(P,sprintf('interaction_m%d.csv',mesh)),'TextType','string'); T = readtable(fullfile(P,'master_results.csv'),'TextType','string'); T = T(T.mesh==mesh & ~isnan(T.peak_kN),:);
P0 = T.peak_kN(T.type=="intact"); dd = [.05 .10]; ph = [0 180]; col = [0 .45 .70; .84 .37 0]; mk = 'os'; tl = {'\phi = 0\circ (dented side)','\phi = 180\circ (opposite side)'};
% strength against distance
f = style_fig(15.9,6.6);
for j = 1:2
  a = subplot(1,2,j,'Parent',f); hold(a,'on'); q = sortrows(T(T.type=="patch" & T.phi==ph(j),:),'s_D'); plot(a,q.s_D,q.peak_kN/P0,'k-d','MarkerFaceColor','w','MarkerSize',4.5,'DisplayName','patch only, {\itR}_c');
  for k = 1:2
    r = sortrows(I(I.phi==ph(j) & abs(I.dd_D-dd(k))<1e-9,:),'s_D'); R = T.peak_kN(T.type=="dent" & abs(T.dd_D-dd(k))<1e-9)/P0;
    plot(a,[0 4],[R R],'--','Color',col(k,:),'DisplayName',sprintf('dent %.2f{\\itD} only, {\\itR}_d',dd(k))); plot(a,r.s_D,r.R_dc,['-' mk(k)],'Color',col(k,:),'MarkerFaceColor',col(k,:),'MarkerSize',4.5,'DisplayName',sprintf('dent %.2f{\\itD} and patch, {\\itR}_{dc}',dd(k)));
  end
  xlabel(a,'Axial distance {\its}/{\itD}'); ylabel(a,'Peak load / intact peak load'); title(a,tl{j},'FontWeight','normal'); xlim(a,[-.1 4.1]); A(j) = a; %#ok<AGROW>
end
linkaxes(A,'y'); ylim(A(1),[.48 .94]); set(f,'Position',[2 2 15.9 7.3],'PaperSize',[15.9 7.3],'PaperPosition',[0 0 15.9 7.3]); set(A(1),'Position',[.085 .36 .39 .57]); set(A(2),'Position',[.585 .36 .39 .57]); lg = legend(A(1),'NumColumns',3,'FontSize',8,'Box','off'); lg.Position(1:2) = [.5-lg.Position(3)/2 .02]; save_fig(f,'fig_strength');
% interaction ratios against gap
f = style_fig(15.9,6.6); nm = {'{\itI}_{min}','{\itI}_{prod}'}; fd = {'I_min','I_prod'};
for j = 1:2
  a = subplot(1,2,j,'Parent',f); hold(a,'on'); gx = [min(I.g_D)-.1 max(I.g_D)+.1]; patch(a,gx([1 2 2 1]),1+u*[-1 -1 1 1],[.88 .92 .88],'EdgeColor','none','DisplayName',sprintf('1 \\pm %.1f%%',100*u)); plot(a,gx,[1 1],'k-','LineWidth',.5,'HandleVisibility','off'); plot(a,[0 0],[0 2],'k:','LineWidth',.6,'HandleVisibility','off');
  for k = 1:2, for i = 1:2
    r = sortrows(I(I.phi==ph(i) & abs(I.dd_D-dd(k))<1e-9,:),'g_D'); fc = col(k,:); if i==2, fc = [1 1 1]; end
    st = '-'; if i==2, st = '--'; end
    plot(a,r.g_D,r.(fd{j}),[st mk(k)],'Color',col(k,:),'MarkerFaceColor',fc,'MarkerSize',4.5,'DisplayName',sprintf('dent %.2f{\\itD}, \\phi = %d\\circ',dd(k),ph(i)));
  end, end
  xlim(a,gx); v = I.(fd{j}); ylim(a,[min([v;1-u])-.03 max([v;1+u])+.03]); xlabel(a,'Clear gap {\itg}/{\itD}'); ylabel(a,nm{j});
  B(j) = a; %#ok<AGROW>
end
set(B(1),'Position',[.085 .30 .39 .66]); set(B(2),'Position',[.585 .30 .39 .66]); lg = legend(B(1),'NumColumns',5,'FontSize',7.5,'Box','off'); lg.ItemTokenSize = [16 8]; lg.Position(1:2) = [.5-lg.Position(3)/2 .01]; save_fig(f,'fig_interaction');
end
