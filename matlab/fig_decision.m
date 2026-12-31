function fig_decision(mesh)
% (a) decision chart from the screening rule, (b) rule and worst-single-defect estimate against the model for the 20 combined cases
root = fileparts(fileparts(mfilename('fullpath'))); I = readtable(fullfile(root,'results','processed',sprintf('interaction_m%d.csv',mesh)),'TextType','string'); ov = I.phi==0 & I.g_D<0; same = I.phi==0;
k = floor(min([I.I_prod(ov);1])*20+1e-9)/20; est = min(I.R_d,I.R_c); w = est; est(same) = I.R_d(same).*I.R_c(same); est(ov) = k*est(ov);
f = style_fig(15.9,7.6); a = axes('Parent',f,'Position',[.01 .02 .56 .96]); hold(a,'on'); axis(a,[0 10 0 10]); axis(a,'off');
bx(a,5,9.1,5.6,1.3,'Which side of the brace is the patch on?',[.93 .93 .93]); bx(a,2.6,6.2,4.2,1.3,'Do dent and patch overlap?',[.93 .93 .93]);
bx(a,8.1,6.2,3.5,1.6,{'{\itR} = min({\itR}_d, {\itR}_c)','worse single defect'},[.80 .89 .96]); bx(a,1.75,2.7,3.3,1.6,{sprintf('{\\itR} = %.2f {\\itR}_d{\\itR}_c',k),'product, reduced'},[.98 .85 .74]); bx(a,5.45,2.7,3.3,1.6,{'{\itR} = {\itR}_d{\itR}_c','product of both'},[.98 .92 .80]);
ar(a,[3.9 2.9],[8.45 6.9],'dented side','right'); ar(a,[6.4 7.8],[8.45 7.05],'opposite side','left'); ar(a,[2.1 1.8],[5.55 3.55],'yes','right'); ar(a,[3.6 5.1],[5.55 3.55],'no','left');
text(a,5,.75,{'Valid only for {\itD}/{\itt} = 40, \lambda = 0.8, half-wall patch 1{\itD} by 90\circ,','dent 0.05{\itD} to 0.10{\itD}, pure compression, bow away from the dent'},'HorizontalAlignment','center','FontSize',7.5,'FontAngle','italic'); text(a,.1,9.8,'(a)','FontSize',9);
b = axes('Parent',f,'Position',[.665 .16 .32 .76]); hold(b,'on'); l = [.45 1]; patch(b,l([1 2 2 1]),[l(1) l(2) l(2) l(2)],[.97 .91 .90],'EdgeColor','none','HandleVisibility','off'); plot(b,l,l,'k-','LineWidth',.6,'HandleVisibility','off');
plot(b,I.R_dc,w,'^','Color',[.45 .45 .45],'MarkerSize',4.5,'DisplayName','worst single defect'); plot(b,I.R_dc,est,'o','Color',[0 .45 .70],'MarkerFaceColor',[0 .45 .70],'MarkerSize',4,'DisplayName','rule in (a)');
text(b,.47,.965,'unsafe','FontSize',8,'FontAngle','italic'); axis(b,[l l]); xlabel(b,'Model, {\itR}_{dc}'); ylabel(b,'Estimate'); title(b,'(b)','FontWeight','normal'); legend(b,'Location','southeast','FontSize',7.5,'Box','off');
fprintf('k %.2f, worst overestimate rule %.4f, single %.4f\n',k,max(est./I.R_dc)-1,max(w./I.R_dc)-1); save_fig(f,'fig_decision');
end
function bx(a,x,y,w,h,s,c), rectangle(a,'Position',[x-w/2 y-h/2 w h],'Curvature',.15,'FaceColor',c,'EdgeColor',[.3 .3 .3],'LineWidth',.7); text(a,x,y,s,'HorizontalAlignment','center','FontSize',8.5); end
function ar(a,x,y,s,al), plot(a,x,y,'-','Color',[.3 .3 .3],'LineWidth',.8); d = [diff(x) diff(y)]; d = d/norm(d); n = [-d(2) d(1)]; p = [x(2) y(2)]; q = [p; p-.35*d+.13*n; p-.35*d-.13*n]; patch(a,q(:,1),q(:,2),[.3 .3 .3],'EdgeColor','none'); m = [mean(x) mean(y)]; o = .2; if strcmp(al,'right'), o = -.2; end, text(a,m(1)+o,m(2),s,'HorizontalAlignment',al,'FontSize',8); end
