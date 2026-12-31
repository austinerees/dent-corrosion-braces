function save_fig(f,name)
root = fileparts(fileparts(mfilename('fullpath'))); d = fullfile(root,'figures'); if ~isfolder(d), mkdir(d), end
exportgraphics(f,fullfile(d,[name '.png']),'Resolution',500); exportgraphics(f,fullfile(d,[name '.pdf']),'ContentType','vector'); close(f)
end
