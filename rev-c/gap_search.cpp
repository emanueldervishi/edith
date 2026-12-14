// Local signal-layer search. The KiCad board and DRC remain authoritative.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

struct Shape {
    int kind, layers;
    double ax, ay, bx, by, radius, drill;
    std::vector<std::pair<double,double>> vertices;
    bool movable;
};
struct Point { int x, y, z; };

double point_distance(double x, double y, const Shape& s) {
    if (s.kind == 0) {
        return std::hypot(std::max({s.ax-x, x-s.bx, 0.0}), std::max({s.ay-y, y-s.by, 0.0}));
    }
    if (s.kind==2) {
        bool inside=false;
        double closest=std::numeric_limits<double>::infinity();
        for(size_t i=0;i<s.vertices.size();++i) {
            const auto [ax,ay]=s.vertices[i];
            const auto [bx,by]=s.vertices[(i+1)%s.vertices.size()];
            if((ay>y)!=(by>y) && x<ax+(bx-ax)*(y-ay)/(by-ay)) inside=!inside;
            const auto dx=bx-ax,dy=by-ay,scale=dx*dx+dy*dy;
            const auto t=scale ? std::clamp(((x-ax)*dx+(y-ay)*dy)/scale,0.0,1.0) : 0.0;
            closest=std::min(closest,std::hypot(x-ax-dx*t,y-ay-dy*t));
        }
        return inside ? 0.0 : closest;
    }
    const auto dx = s.bx-s.ax, dy = s.by-s.ay;
    const auto length = dx*dx+dy*dy;
    const auto t = length == 0 ? 0 : std::clamp(((x-s.ax)*dx+(y-s.ay)*dy)/length, 0.0, 1.0);
    return std::hypot(x-s.ax-t*dx, y-s.ay-t*dy);
}

int main() {
    double left, top, right, bottom, step, width, margin, via_radius, drill_radius, gap, hole_gap;
    int layer_count, shape_count, source_count, goal_count;
    if (!(std::cin >> left >> top >> right >> bottom >> step >> width >> margin >> via_radius >>
          drill_radius >> gap >> hole_gap >> layer_count >>
          shape_count >> source_count >> goal_count)) return 1;
    if(layer_count<2||layer_count>6) return 1;
    const int nx = static_cast<int>(std::floor((right-left)/step))+1;
    const int ny = static_cast<int>(std::floor((bottom-top)/step))+1;
    const int plane = nx*ny;
    const auto code = [=](int x,int y,int z) { return z*plane+y*nx+x; };
    const auto point = [=](int i) { return Point{i%nx,i%plane/nx,i/plane}; };
    std::vector<unsigned char> bad(layer_count*plane), crowded(layer_count*plane);
    std::vector<unsigned char> no_via(plane), via_crowded(plane);
    const double track_gap = gap+width/2+margin;
    const double via_gap = std::max(gap+via_radius,hole_gap+drill_radius)+margin;
    for (int y=0;y<ny;++y) for(int x=0;x<nx;++x) {
        const double edge = std::min({x*step, y*step, right-left-x*step, bottom-top-y*step});
        if (edge < .25+via_radius) no_via[y*nx+x]=1;
        if (edge < .25+width/2+.015) for(int z=0;z<layer_count;++z) bad[code(x,y,z)]=1;
    }
    for (int k=0;k<shape_count;++k) {
        Shape s{};
        std::cin>>s.kind>>s.layers>>s.ax>>s.ay>>s.bx>>s.by>>s.radius>>s.drill;
        s.movable=s.kind>=10;
        if(s.movable) s.kind-=10;
        if(s.kind==2) {
            size_t count;
            std::cin>>count;
            s.vertices.resize(count);
            for(auto& [x,y]:s.vertices) std::cin>>x>>y;
        }
        const double spread = std::max({s.radius+std::max(track_gap,via_gap),s.drill+.36,.40});
        const int x0=std::max(0,int(std::floor((std::min(s.ax,s.bx)-spread-left)/step)));
        const int y0=std::max(0,int(std::floor((std::min(s.ay,s.by)-spread-top)/step)));
        const int x1=std::min(nx-1,int(std::ceil((std::max(s.ax,s.bx)+spread-left)/step)));
        const int y1=std::min(ny-1,int(std::ceil((std::max(s.ay,s.by)+spread-top)/step)));
        for(int y=y0;y<=y1;++y) for(int x=x0;x<=x1;++x) {
            const double xx=left+x*step, yy=top+y*step;
            const double dist=point_distance(xx,yy,s);
            const double track_separation = std::max(s.radius+track_gap,
                s.drill>0 ? s.drill+hole_gap+width/2+margin : 0.);
            if(s.layers && dist<track_separation) {
                auto& mask=s.movable?crowded:bad;
                for(int layer=0;layer<layer_count;++layer) if(s.layers&(1<<layer)) mask[code(x,y,layer)]=1;
            }
            if(s.layers && dist<s.radius+via_gap)
                (s.movable?via_crowded:no_via)[y*nx+x]=1;
            if ((s.kind==0 || s.kind==2) && dist < via_radius+.003)
                no_via[y*nx+x]=1;
            if(s.drill>0 && std::hypot(xx-s.ax, yy-s.ay)<s.drill+.20+drill_radius+.01)
                (s.movable?via_crowded:no_via)[y*nx+x]=1;
        }
    }
    const auto read_terminal = [&](){
        double x,y;
        int z;
        std::cin>>x>>y>>z;
        return Point{int(std::lround((x-left)/step)),int(std::lround((y-top)/step)),z};
    };
    std::vector<Point> sources,goals;
    const auto on_board = [=](Point p) { return p.x>=0&&p.x<nx&&p.y>=0&&p.y<ny&&p.z>=0&&p.z<layer_count; };
    for(int i=0;i<source_count;++i) { auto p=read_terminal(); if(on_board(p)&&!bad[code(p.x,p.y,p.z)]) sources.push_back(p); }
    for(int i=0;i<goal_count;++i) { auto p=read_terminal(); if(on_board(p)&&!bad[code(p.x,p.y,p.z)]) goals.push_back(p); }
    if(sources.empty()||goals.empty()) return 0;
    const auto heuristic = [&](int x,int y) {
        double nearest=std::numeric_limits<double>::infinity();
        for(auto g:goals) {
            const int a=std::abs(g.x-x), b=std::abs(g.y-y);
            nearest=std::min(nearest, double(std::max(a,b))+.41421356*std::min(a,b));
        }
        return nearest;
    };
    std::vector<int> parent(layer_count*plane,-2);
    std::vector<float> cost(layer_count*plane,std::numeric_limits<float>::infinity());
    std::vector<unsigned char> end(layer_count*plane);
    for(auto g:goals) end[code(g.x,g.y,g.z)]=1;
    using Entry=std::pair<double,int>;
    std::priority_queue<Entry,std::vector<Entry>,std::greater<Entry>> queue;
    for(auto s:sources) {
        const auto i=code(s.x,s.y,s.z);
        cost[i]=0;
        parent[i]=-1;
        queue.emplace(heuristic(s.x,s.y),i);
    }
    const auto relax = [&](int i,int x,int y,int z,float added) {
        const auto j=code(x,y,z);
        if(crowded[j]) added+=24;
        if(bad[j]||cost[i]+added>=cost[j]) return;
        cost[j]=cost[i]+added;
        parent[j]=i;
        queue.emplace(cost[j]+heuristic(x,y),j);
    };
    int found=-1;
    while(!queue.empty()) {
        const auto [value,i]=queue.top(); queue.pop();
        const auto p=point(i);
        if(value>cost[i]+heuristic(p.x,p.y)+1e-5) continue;
        if(end[i]) {found=i;break;}
        for(int dx=-1;dx<=1;++dx) for(int dy=-1;dy<=1;++dy) {
            if(!dx&&!dy) continue;
            const auto x=p.x+dx,y=p.y+dy;
            if(x<0||x>=nx||y<0||y>=ny) continue;
            if(dx&&dy&& (bad[code(x,p.y,p.z)]||bad[code(p.x,y,p.z)])) continue;
            relax(i,x,y,p.z,dx&&dy?1.41421356f:1.0f);
        }
        if(!no_via[p.y*nx+p.x]) {
            bool clear=true;
            for(int layer=0;layer<layer_count;++layer) clear=clear&&!bad[code(p.x,p.y,layer)];
            if(clear) for(int layer=0;layer<layer_count;++layer)
                if(layer!=p.z) relax(i,p.x,p.y,layer,float((2.4+(via_crowded[p.y*nx+p.x]?5.0:0.0))/step));
        }
    }
    if(found<0) return 0;
    std::vector<Point> path;
    for(int i=found;i>=0;i=parent[i]) path.push_back(point(i));
    std::reverse(path.begin(),path.end());
    for(size_t i=0;i<path.size();++i) {
        auto p=path[i];
        if(i>0&&i+1<path.size()) {
            const auto a=path[i-1], b=path[i+1];
            if(a.z==p.z&&p.z==b.z&&p.x-a.x==b.x-p.x&&p.y-a.y==b.y-p.y) continue;
        }
        std::cout<<left+p.x*step<<' '<<top+p.y*step<<' '<<p.z<<'\n';
    }
}
