function fig_curves(mesh)
% Load against end shortening in the compression step: (a) dent 0.10D, (b) dent 0.05D, patch on the dented side, with the patch at 2D on the opposite side for comparison
root = fileparts(fileparts(mfilename('fullpath'))); P = fullfile(root,'workbench','production'); Py = pi*(508-12.7)*12.7*355/1e3; dd = {'D10','D05'}; nm = {'(a) dent 0.10{\itD}','(b) dent 0.05{\itD}'};
f = style_fig(15.9,6.8);
for j = 1:2
  a = subplot(1,2,j,'Parent',f); hold(a,'on'); t = dd{j};
  C = {'INTACT','intact','k','-'; t,'dent only',[.5 .5 .5],'--'; [t '_C50_S000_P000'],'{\its} = 0',[.84 .37 0],'-'; [t '_C50_S100_P000'],'{\its} = 1{\itD}',[0 .45 .70],'-'; [t '_C50_S400_P000'],'{\its} = 4{\itD}',[0 .62 .45],'-.'; [t '_C50_S200_P180'],'{\its} = 2{\itD}, opposite',[.80 .47 .65],':'};
  for k = 1:size(C,1)
    q = fullfile(P,sprintf('%s_m%d_curve.csv',C{k,1},mesh)); if ~isfile(q), fprintf('no curve yet: %s\n',C{k,1}); continue, end
    T = sortrows(readtable(q),'time'); if k > 1, T = T(T.time >= 4,:); end      % dented runs: load step 5 starts at time 4
    plot(a,T.shortening_mm,abs(T.Rz_fixed_N)/1e3/Py,C{k,4},'Color',C{k,3},'DisplayName',C{k,2});
  end
  xlabel(a,'End shortening (mm)'); ylabel(a,'Load / squash load'); xlim(a,[0 28]); ylim(a,[0 1.25]); yticks(a,0:.2:1.2); title(a,nm{j},'FontWeight','normal'); l = legend(a,'Location','north','NumColumns',2,'FontSize',7.5,'Box','off'); l.ItemTokenSize = [18 8];
end
save_fig(f,'fig_curves');
end
