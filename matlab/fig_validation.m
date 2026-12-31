function fig_validation
% Model/test ratio of every validation tube by group; the groups and tubes that missed a rule are shown as well
root = fileparts(fileparts(mfilename('fullpath'))); V = readtable(fullfile(root,'validation','validation_results.csv'),'TextType','string');
f = style_fig(7.6,6.6); a = axes(f); hold(a,'on'); G = ["dented","corroded","both","corroded, first check"]; nm = {'Dented','Corroded\newline(yield load)','Dent and\newlinewall loss','Corroded\newline(first set)'};
c = [0 .45 .70; .84 .37 0; 0 .62 .45; .5 .5 .5]; mk = 'os^d'; patch(a,[.4 4.6 4.6 .4],[.9 .9 1.1 1.1],[.90 .93 .90],'EdgeColor','none'); plot(a,[.4 4.6],[1 1],'k-','LineWidth',.6);
for k = 1:4
  q = sort(V.ratio(V.group == G(k) & V.run_ok)); if isempty(q), continue, end
  n = numel(q); x = k + .26*linspace(-1,1,n)'*(n>1); plot(a,x,q,mk(k),'Color',c(k,:),'MarkerFaceColor',c(k,:),'MarkerSize',4.5); plot(a,k+[-.33 .33],mean(q)*[1 1],'--','Color',c(k,:),'LineWidth',1);
end
set(a,'XLim',[.4 4.6],'XTick',1:4,'XTickLabel',nm,'YLim',[.55 1.75]); a.XAxis.FontSize = 8; ylabel(a,'Model / test'); save_fig(f,'fig_validation');
end
