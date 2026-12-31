function fig_sequence
% Schematic: loading sequence (top) and definitions of s, g, phi (bottom). Lengths are not to scale.
f = style_fig(15.9,8.6); T = {'1 Press','2 Withdraw','3 Hold end','4 Remove steel','5 Compress'}; gr = [.55 .55 .55]; bl = [0 .45 .70]; rd = [.84 .37 0];
x = linspace(-1,1,400);
for k = 1:5
  a = axes(f,'Position',[.01+(k-1)*.198 .56 .188 .40]); hold(a,'on'); axis(a,[-1.22 1.22 -.75 .95]); axis(a,'off'); dp = [.20 .14 .14 .14 .14]; bw = [.04 .05 .05 .05 .16];
  b = -bw(k)*cos(pi*x/2); d = dp(k)*exp(-(x/.20).^2); top = .2+b-d; bot = -.2+b; fill(a,[x fliplr(x)],[top fliplr(bot)],[.90 .92 .95],'EdgeColor','k','LineWidth',.9);
  if k <= 2, y0 = top(200)+.125+(k==2)*.16; t = linspace(0,2*pi,80); fill(a,.205*cos(t),y0+.125*sin(t),gr,'EdgeColor','k'); if k == 1, arrow(a,0,y0+.50,0,y0+.17,rd); else, arrow(a,0,y0+.17,0,y0+.42,rd); end, end
  if k >= 4, q = x > .40 & x < .72; xs = x(q); tp = top(q); fill(a,[xs fliplr(xs)],[tp fliplr(tp-.045)],rd,'EdgeColor','none'); end
  plot(a,-1,-.27,'^','MarkerFaceColor','k','MarkerEdgeColor','k','MarkerSize',5);
  if k <= 2, plot(a,1,-.27,'o','MarkerFaceColor','w','MarkerEdgeColor','k','MarkerSize',5); else, plot(a,1,-.27,'^','MarkerFaceColor','k','MarkerEdgeColor','k','MarkerSize',5); end
  if k == 5, arrow(a,1.22,0,1.02,0,bl); arrow(a,-1.22,0,-1.02,0,bl); end
  text(a,0,-.62,T{k},'HorizontalAlignment','center','FontWeight','bold');
end
a = axes(f,'Position',[.02 .02 .66 .50]); hold(a,'on'); axis(a,[-1.6 3 -1.05 1.15]); axis(a,'off'); x = linspace(-1.5,2.9,900); d = .30*exp(-(x/.357).^2);
fill(a,[x fliplr(x)],[.5-d -.5*ones(size(x))],[.90 .92 .95],'EdgeColor','k'); q = x > 1.4 & x < 2.4; fill(a,[x(q) fliplr(x(q))],[.5*ones(1,nnz(q)) .42*ones(1,nnz(q))],rd,'EdgeColor','none');
dim(a,-.42,.42,.72,'{\itL}_d'); dim(a,1.4,2.4,.72,'{\itL}_c'); dim(a,.42,1.4,.72,'{\itg}'); dim(a,0,1.9,1.02,'{\its}'); for v = [0 1.9], plot(a,[v v],[-.55 .68],'k-.','LineWidth',.5); plot(a,[v v],[.98 1.06],'k-','LineWidth',.5); end
for v = [-.42 .42 1.4 2.4], plot(a,[v v],[.42 .78],'-','Color',gr,'LineWidth',.5); end
text(a,0,-.75,'dent centre','HorizontalAlignment','center'); text(a,1.9,-.75,'patch centre','HorizontalAlignment','center');
a = axes(f,'Position',[.72 .02 .26 .50]); hold(a,'on'); axis(a,'equal'); axis(a,[-1.15 1.65 -1.35 1.3]); axis(a,'off'); t = linspace(0,2*pi,400); ph = deg2rad(90); u = angle(exp(1i*(t-pi/2))); dn = .24*exp(-(u/.42).^2); ro = 1-dn; ri = .88-dn;
fill(a,[ro.*cos(t) fliplr(ri.*cos(t))],[ro.*sin(t) fliplr(ri.*sin(t))],[.90 .92 .95],'EdgeColor','none'); plot(a,ro.*cos(t),ro.*sin(t),'k','LineWidth',.9); plot(a,ri.*cos(t),ri.*sin(t),'k','LineWidth',.9);
w = pi/2-linspace(ph-pi/4,ph+pi/4,80); fill(a,[1.0*cos(w) .94*fliplr(cos(w))],[1.0*sin(w) .94*fliplr(sin(w))],rd,'EdgeColor','none'); plot(a,[0 0],[0 1.02],'k-.','LineWidth',.5); plot(a,[0 1.12],[0 0],'k-.','LineWidth',.5);
w = linspace(0,ph,40); plot(a,.40*sin(w),.40*cos(w),'Color',bl); text(a,.36,.42,'\phi','Color',bl); text(a,0,1.12,'dent','HorizontalAlignment','center'); text(a,1.16,.0,'patch'); text(a,.1,-1.22,'section, seen along the brace','HorizontalAlignment','center');
save_fig(f,'fig_sequence');
end
function arrow(a,x1,y1,x2,y2,c), quiver(a,x1,y1,x2-x1,y2-y1,0,'Color',c,'LineWidth',1.3,'MaxHeadSize',2.5); end
function dim(a,x1,x2,y,t)
plot(a,[x1 x2],[y y],'k','LineWidth',.7); plot(a,x1,y,'k<','MarkerSize',3,'MarkerFaceColor','k'); plot(a,x2,y,'k>','MarkerSize',3,'MarkerFaceColor','k'); text(a,(x1+x2)/2,y+.02,t,'HorizontalAlignment','center','VerticalAlignment','bottom');
end
