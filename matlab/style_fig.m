function f = style_fig(w,h)
% Common look of all figures: Times New Roman 9 pt at final size, colours that also differ in grey
f = figure('Visible','off','Units','centimeters','Position',[2 2 w h],'PaperUnits','centimeters','PaperSize',[w h],'PaperPosition',[0 0 w h],'Color','w');
set(f,'DefaultAxesFontName','Times New Roman','DefaultTextFontName','Times New Roman','DefaultAxesFontSize',9,'DefaultTextFontSize',9,'DefaultLineLineWidth',1.1,'DefaultAxesBox','on','DefaultAxesTickDir','out');
end
