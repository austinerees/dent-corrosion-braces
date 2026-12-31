function fig_bow(mesh)
% Bow test: braces bent as much as the 0.10D dent bends them, but with no dent. (a) peak load, (b) ratio to the worse single condition. Draws nothing until the runs exist.
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'workbench','production'); g = fullfile(P,sprintf('BOW_m%d.json',mesh));
if ~isfile(g), fprintf('bow test not run yet, no figure drawn\n'); return, end
q = jsondecode(fileread(g)); B = struct('id',{},'pk',{}); for k = 1:numel(q.cases), c = q.cases(k); if iscell(c), c = c{1}; end, if isfield(c,'ok') && c.ok, B(end+1) = struct('id',c.id,'pk',c.peak_kN); end, end %#ok<AGROW>
T = readtable(fullfile(root,'results','processed','master_results.csv'),'TextType','string'); T = T(T.mesh==mesh,:); I = readtable(fullfile(root,'results','processed',sprintf('interaction_m%d.csv',mesh)),'TextType','string');
P0 = T.peak_kN(T.type=="intact"); pk = @(id) one(B,sprintf('%s_m%d',id,mesh))/P0; Rb = pk('BOW_INTACT'); S = [1 2 4]; I = I(abs(I.dd_D-.10)<1e-9,:); D = sortrows(I(I.phi==0 & ismember(I.s_D,S),:),'s_D');
rb = arrayfun(@(s) pk(sprintf('BOW_D00_C50_S%03d_P000',100*s)),S); ro = pk('BOW_D00_C50_S200_P180'); O = I(I.phi==180 & I.s_D==2,:); c = [.84 .37 0; .35 .35 .35];
f = style_fig(15.9,6.6); a = subplot(1,2,1,'Parent',f); hold(a,'on');
plot(a,S,D.R_c,'k-d','MarkerFaceColor','w','MarkerSize',4.5,'DisplayName','patch, start bow only'); plot(a,S,D.R_dc,'-s','Color',c(1,:),'MarkerFaceColor',c(1,:),'MarkerSize',4.5,'DisplayName','patch and 0.10{\itD} dent'); plot(a,S,rb,'--^','Color',c(2,:),'MarkerFaceColor',c(2,:),'MarkerSize',4.5,'DisplayName','patch and same bow, no dent');
plot(a,[1 4],D.R_d(1)*[1 1],':','Color',c(1,:),'DisplayName','dent only'); plot(a,[1 4],[Rb Rb],':','Color',c(2,:),'DisplayName','same bow only');
xlabel(a,'Axial distance {\its}/{\itD}'); ylabel(a,'Peak load / intact peak load'); xlim(a,[.8 4.2]); title(a,'(a)','FontWeight','normal'); legend(a,'Location','southoutside','NumColumns',2,'FontSize',7.5,'Box','off');
b = subplot(1,2,2,'Parent',f); hold(b,'on'); patch(b,[.8 4.2 4.2 .8],[.98 .98 1.02 1.02],[.88 .92 .88],'EdgeColor','none','DisplayName','1 \pm 2%'); plot(b,[.8 4.2],[1 1],'k-','LineWidth',.5,'HandleVisibility','off');
plot(b,S,D.I_min,'-s','Color',c(1,:),'MarkerFaceColor',c(1,:),'MarkerSize',4.5,'DisplayName','dent, dented side'); plot(b,S,rb(:)./min(Rb,D.R_c),'--^','Color',c(2,:),'MarkerFaceColor',c(2,:),'MarkerSize',4.5,'DisplayName','bow, same side');
plot(b,2,O.I_min,'s','Color',c(1,:),'MarkerSize',5,'DisplayName','dent, opposite side'); plot(b,2,ro/min(Rb,O.R_c),'^','Color',c(2,:),'MarkerSize',5,'DisplayName','bow, opposite side');
xlabel(b,'Axial distance {\its}/{\itD}'); ylabel(b,'{\itI}_{min}'); xlim(b,[.8 4.2]); ylim(b,[.75 1.05]); title(b,'(b)','FontWeight','normal'); legend(b,'Location','southoutside','NumColumns',2,'FontSize',7.5,'Box','off'); set(a,'Position',[.09 .40 .38 .50]); set(b,'Position',[.60 .40 .38 .50]);
fprintf('bow only %.4f, dent only %.4f\n',Rb,D.R_d(1)); disp(table(S(:),D.R_c,D.R_dc,rb(:),D.I_min,rb(:)./min(Rb,D.R_c),'VariableNames',{'s_D','R_c','R_dent_patch','R_bow_patch','I_dent','I_bow'})); fprintf('opposite 2D: bow and patch %.4f, ratio %.4f\n',ro,ro/min(Rb,O.R_c)); save_fig(f,'fig_bow');
end
function v = one(B,id), k = strcmp({B.id},id); v = NaN; if any(k), v = B(k).pk; end, end
