/*
 * puzzle_core.cpp
 * C++ core for 8/15-puzzle: BFS, A*, BA*, IDA*
 * Usage: ./puzzle_core <n> <tile0> <tile1> ... <tileN*N-1>
 * Output: JSON  {"bfs":{...},"astar":{...},"bastar":{...},"idastar":{...}}
 */
#include <bits/stdc++.h>
using namespace std;

typedef vector<int> State;

// ── helpers ──────────────────────────────────────────────────────────────────

int manhattan(const State& s, int n){
    int d=0;
    for(int i=0;i<n*n;i++){
        if(s[i]==0) continue;
        int g=s[i]-1;
        d+=abs(i/n - g/n)+abs(i%n - g%n);
    }
    return d;
}

int linear_conflict(const State& s, int n){
    int lc=manhattan(s,n);
    // row conflicts
    for(int r=0;r<n;r++){
        for(int c=0;c<n-1;c++){
            int t1=s[r*n+c];
            if(t1==0 || (t1-1)/n!=r) continue;
            for(int c2=c+1;c2<n;c2++){
                int t2=s[r*n+c2];
                if(t2==0 || (t2-1)/n!=r) continue;
                if(t1>t2) lc+=2;
            }
        }
    }
    // col conflicts
    for(int c=0;c<n;c++){
        for(int r=0;r<n-1;r++){
            int t1=s[r*n+c];
            if(t1==0 || (t1-1)%n!=c) continue;
            for(int r2=r+1;r2<n;r2++){
                int t2=s[r2*n+c];
                if(t2==0 || (t2-1)%n!=c) continue;
                if(t1>t2) lc+=2;
            }
        }
    }
    return lc;
}

State goal_state(int n){
    State g(n*n);
    iota(g.begin(),g.end(),1);
    g[n*n-1]=0;
    return g;
}

vector<State> neighbors(const State& s, int n){
    vector<State> nb;
    int p=find(s.begin(),s.end(),0)-s.begin();
    int r=p/n, c=p%n;
    int dr[]={-1,1,0,0}, dc[]={0,0,-1,1};
    for(int d=0;d<4;d++){
        int nr=r+dr[d], nc=c+dc[d];
        if(nr<0||nr>=n||nc<0||nc>=n) continue;
        State ns=s;
        swap(ns[p], ns[nr*n+nc]);
        nb.push_back(ns);
    }
    return nb;
}

struct Result { long long nodes; int steps; double elapsed; bool found; };

// ── BFS ──────────────────────────────────────────────────────────────────────

Result bfs(const State& start, int n, long long limit){
    auto t0=chrono::steady_clock::now();
    State goal=goal_state(n);
    if(start==goal) return {0,0,0.0,true};
    unordered_map<size_t,int> dist;
    // use hash of vector
    auto hv=[&](const State& s){ size_t h=0; for(int x:s) h=h*31+x; return h; };
    queue<pair<State,int>> q;
    q.push({start,0});
    dist[hv(start)]=0;
    long long nodes=0;
    while(!q.empty()){
        auto [s,g]=q.front(); q.pop();
        nodes++;
        if(nodes>limit){
            auto t1=chrono::steady_clock::now();
            double el=chrono::duration<double>(t1-t0).count();
            return {nodes,-1,el,false};
        }
        for(auto& ns:neighbors(s,n)){
            size_t h=hv(ns);
            if(dist.count(h)) continue;
            int ng=g+1;
            dist[h]=ng;
            if(ns==goal){
                auto t1=chrono::steady_clock::now();
                double el=chrono::duration<double>(t1-t0).count();
                return {nodes,ng,el,true};
            }
            q.push({ns,ng});
        }
    }
    auto t1=chrono::steady_clock::now();
    return {nodes,-1,chrono::duration<double>(t1-t0).count(),false};
}

// ── A* ───────────────────────────────────────────────────────────────────────

Result astar(const State& start, int n, long long limit){
    auto t0=chrono::steady_clock::now();
    State goal=goal_state(n);
    auto hv=[](const State& s){ size_t h=0; for(int x:s) h=h*31+x; return h; };
    // (f, g, state)
    using T=tuple<int,int,State>;
    priority_queue<T,vector<T>,greater<T>> pq;
    unordered_map<size_t,int> best;
    int h0=linear_conflict(start,n);
    pq.push({h0,0,start});
    best[hv(start)]=0;
    long long nodes=0;
    while(!pq.empty()){
        auto [f,g,s]=pq.top(); pq.pop();
        size_t sh=hv(s);
        if(best.count(sh) && best[sh]<g) continue;
        nodes++;
        if(nodes>limit){
            auto t1=chrono::steady_clock::now();
            return {nodes,-1,chrono::duration<double>(t1-t0).count(),false};
        }
        if(s==goal){
            auto t1=chrono::steady_clock::now();
            return {nodes,g,chrono::duration<double>(t1-t0).count(),true};
        }
        for(auto& ns:neighbors(s,n)){
            int ng=g+1;
            size_t nh=hv(ns);
            if(best.count(nh) && best[nh]<=ng) continue;
            best[nh]=ng;
            pq.push({ng+linear_conflict(ns,n),ng,ns});
        }
    }
    auto t1=chrono::steady_clock::now();
    return {nodes,-1,chrono::duration<double>(t1-t0).count(),false};
}

// ── BA* (bidirectional A*) ────────────────────────────────────────────────────

Result bastar(const State& start, int n, long long limit){
    auto t0=chrono::steady_clock::now();
    State goal=goal_state(n);
    auto hv=[](const State& s){ size_t h=0; for(int x:s) h=h*31+x; return h; };
    using T=tuple<int,int,State>;
    // forward: start→goal, backward: goal→start
    priority_queue<T,vector<T>,greater<T>> fwd, bwd;
    unordered_map<size_t,int> gF, gB;
    int h0=linear_conflict(start,n);
    fwd.push({h0,0,start});  gF[hv(start)]=0;
    bwd.push({0,0,goal});    gB[hv(goal)]=0;
    int mu=INT_MAX;
    long long nodes=0;
    while(!fwd.empty()||!bwd.empty()){
        // pick side with smaller top f
        int ff= fwd.empty()?INT_MAX:get<0>(fwd.top());
        int fb= bwd.empty()?INT_MAX:get<0>(bwd.top());
        if(min(ff,fb)>=mu) break;
        if(nodes>limit){
            auto t1=chrono::steady_clock::now();
            return {nodes,-1,chrono::duration<double>(t1-t0).count(),false};
        }
        bool do_fwd=(ff<=fb);
        auto& pq  = do_fwd? fwd : bwd;
        auto& gMe = do_fwd? gF  : gB;
        auto& gOp = do_fwd? gB  : gF;
        auto [f,g,s]=pq.top(); pq.pop();
        size_t sh=hv(s);
        if(gMe.count(sh) && gMe[sh]<g) continue;
        nodes++;
        for(auto& ns:neighbors(s,n)){
            int ng=g+1;
            size_t nh=hv(ns);
            if(gMe.count(nh) && gMe[nh]<=ng) continue;
            gMe[nh]=ng;
            if(gOp.count(nh)){
                mu=min(mu, ng+gOp[nh]);
            }
            int h=linear_conflict(ns,n);
            pq.push({ng+h,ng,ns});
        }
    }
    auto t1=chrono::steady_clock::now();
    double el=chrono::duration<double>(t1-t0).count();
    if(mu<INT_MAX) return {nodes,mu,el,true};
    return {nodes,-1,el,false};
}

// ── IDA* ─────────────────────────────────────────────────────────────────────

static long long ida_nodes;
static double ida_time_limit;
static chrono::steady_clock::time_point ida_t0;
static bool ida_timeout;

int ida_dfs(const State& s, const State& goal, int n, int g, int threshold, State& prev){
    int h=linear_conflict(s,n);
    int f=g+h;
    if(f>threshold) return f;
    if(s==goal) return -1; // found
    if(chrono::duration<double>(chrono::steady_clock::now()-ida_t0).count()>ida_time_limit){
        ida_timeout=true; return INT_MAX;
    }
    int mn=INT_MAX;
    auto hv=[](const State& s){ size_t h=0; for(int x:s) h=h*31+x; return h; };
    size_t ph=hv(prev);
    for(auto& ns:neighbors(s,n)){
        if(hv(ns)==ph) continue;
        ida_nodes++;
        State tmp=s;
        int t=ida_dfs(ns,goal,n,g+1,threshold,tmp);
        if(t==-1){ prev=ns; return -1; }
        if(ida_timeout) return INT_MAX;
        mn=min(mn,t);
    }
    return mn;
}

Result idastar(const State& start, int n, double time_limit){
    auto t0=chrono::steady_clock::now();
    State goal=goal_state(n);
    ida_t0=t0;
    ida_time_limit=time_limit;
    ida_timeout=false;
    ida_nodes=0;
    int threshold=linear_conflict(start,n);
    while(true){
        State prev={}; // empty = no previous
        int t=ida_dfs(start,goal,n,0,threshold,prev);
        double el=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
        if(t==-1) return {ida_nodes,threshold,el,true};
        if(ida_timeout||t==INT_MAX) return {ida_nodes,-1,el,false};
        threshold=t;
    }
}

// ── JSON output ───────────────────────────────────────────────────────────────

void print_json(const string& name, const Result& r){
    cout<<"\""<<name<<"\":{"
        <<"\"nodes\":"<<r.nodes<<","
        <<"\"steps\":"<<r.steps<<","
        <<"\"elapsed\":"<<fixed<<setprecision(4)<<r.elapsed<<","
        <<"\"found\":"<<(r.found?"true":"false")
        <<"}";
}

int main(int argc, char* argv[]){
    if(argc<2){ cerr<<"Usage: puzzle_core <n> <tiles...>\n"; return 1; }
    int n=atoi(argv[1]);
    State start(n*n);
    for(int i=0;i<n*n;i++) start[i]=atoi(argv[2+i]);

    // limits
    long long bfs_limit  = (n==3)?500000LL   : 5000000LL;
    long long as_limit   = (n==3)?1000000LL  : 20000000LL;
    long long bas_limit  = (n==3)?1000000LL  : 20000000LL;
    double    ida_tlimit = (n==3)?30.0        : 300.0;

    Result rb  = bfs    (start,n,bfs_limit);
    Result ra  = astar  (start,n,as_limit);
    Result rba = bastar (start,n,bas_limit);
    Result ri  = idastar(start,n,ida_tlimit);

    cout<<"{";
    print_json("bfs",rb);    cout<<",";
    print_json("astar",ra);  cout<<",";
    print_json("bastar",rba);cout<<",";
    print_json("idastar",ri);
    cout<<"}"<<endl;
    return 0;
}
