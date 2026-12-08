
#include <algorithm>
#include <ctime>
#include <iostream>
#include <list>
#include <map>
#include <string>
#include <vector>
using namespace std;
enum SnapshotType { SINGLE, PRE, POST };
struct Snapshot {
 unsigned num, pair; time_t date; string cleanup; SnapshotType type;
 map<string,string> userdata;
 unsigned getNum() const { return num; }
 time_t getDate() const { return date; }
 const string& getCleanup() const { return cleanup; }
 SnapshotType getType() const { return type; }
 const map<string,string>& getUserdata() const { return userdata; }
};
struct ProxySnapshots {
 vector<Snapshot> rows;
 using iterator=vector<Snapshot>::iterator;
 using const_iterator=iterator;
 unsigned default_id=0,active_id=0;
 iterator begin(){return rows.begin();} iterator end(){return rows.end();}
 iterator by_id(unsigned id){return find_if(begin(),end(),[id](const Snapshot&s){return s.num==id;});}
 iterator getDefault(){return by_id(default_id);}
 iterator getActive(){return by_id(active_id);}
 iterator findPost(iterator it){return by_id(it->pair);}
 iterator findPre(iterator it){return by_id(it->pair);}
};
struct Range { enum Value{MIN,MAX}; unsigned n; unsigned value(Value)const{return n;} };
struct Parameters {time_t min_age=0; virtual ~Parameters()=default;};
struct NumberParameters: Parameters {Range limit,limit_important;};
struct ProxyCleanable {};
class Cleaner {
public:
 Cleaner(ProxyCleanable&,bool,const Parameters&p):parameters(p){}
 virtual ~Cleaner()=default;
 virtual list<ProxySnapshots::iterator> calculate_candidates(ProxySnapshots&,const Range::Value&)=0;
 list<ProxySnapshots::iterator> run(ProxySnapshots&s){auto r=calculate_candidates(s,Range::MAX);filter(s,r);return r;}
protected:
 struct younger_than {
  younger_than(time_t t):t(t){}
  bool operator()(ProxySnapshots::const_iterator it){return it->getDate()>t;}
  const time_t t;
 };
 void filter(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_undeletables(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_min_age(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_pre_post(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 const Parameters& parameters;
};
static time_t fixture_now;
#define time(ptr) fixture_now
void
Cleaner::filter(ProxySnapshots& snapshots, list<ProxySnapshots::iterator>& tmp) const
{
    filter_undeletables(snapshots, tmp);
    filter_min_age(snapshots, tmp);
    filter_pre_post(snapshots, tmp);
}


void
Cleaner::filter_undeletables(ProxySnapshots& snapshots, list<ProxySnapshots::iterator>& tmp) const
{
    vector<ProxySnapshots::const_iterator> undeletables;

    ProxySnapshots::const_iterator default_snapshot = snapshots.getDefault();
    if (default_snapshot != snapshots.end())
	undeletables.push_back(default_snapshot);

    ProxySnapshots::const_iterator active_snapshot = snapshots.getActive();
    if (active_snapshot != snapshots.end())
	undeletables.push_back(active_snapshot);

    for (ProxySnapshots::const_iterator undeletable : undeletables)
    {
	list<ProxySnapshots::iterator>::iterator keep = find_if(tmp.begin(), tmp.end(),
	    [undeletable](ProxySnapshots::iterator it){ return undeletable->getNum() == it->getNum(); });

	if (keep != tmp.end())
	    tmp.erase(keep);
    }
}


void
Cleaner::filter_min_age(ProxySnapshots& snapshots, list<ProxySnapshots::iterator>& tmp) const
{
    time_t now = time(NULL);
    tmp.remove_if(younger_than(now - parameters.min_age));
}


void
Cleaner::filter_pre_post(ProxySnapshots& snapshots, list<ProxySnapshots::iterator>& tmp) const
{
    list<ProxySnapshots::iterator> ret;

    for (list<ProxySnapshots::iterator>::iterator it1 = tmp.begin(); it1 != tmp.end(); ++it1)
    {
	if ((*it1)->getType() == PRE)
	{
	    ProxySnapshots::const_iterator it2 = snapshots.findPost(*it1);
	    if (it2 != snapshots.end())
	    {
		if (find(tmp.begin(), tmp.end(), it2) == tmp.end())
		    continue;
	    }
	}

	if ((*it1)->getType() == POST)
	{
	    ProxySnapshots::const_iterator it2 = snapshots.findPre(*it1);
	    if (it2 != snapshots.end())
	    {
		if (find(tmp.begin(), tmp.end(), it2) == tmp.end())
		    continue;
	    }
	}

	ret.push_back(*it1);
    }

    swap(ret, tmp);
}


class NumberCleaner : public Cleaner
{

public:

    NumberCleaner(ProxyCleanable& cleanable, bool verbose, const NumberParameters& parameters)
	: Cleaner(cleanable, verbose, parameters) {}

private:

    bool
    is_important(ProxySnapshots::const_iterator it1)
    {
	map<string, string>::const_iterator it2 = it1->getUserdata().find("important");
	return it2 != it1->getUserdata().end() && it2->second == "yes";
    }


    list<ProxySnapshots::iterator>
    calculate_candidates(ProxySnapshots& snapshots, const Range::Value& value) override
    {
	const NumberParameters& parameters = dynamic_cast<const NumberParameters&>(Cleaner::parameters);

	list<ProxySnapshots::iterator> ret;

	for (ProxySnapshots::iterator it = snapshots.begin(); it != snapshots.end(); ++it)
	{
	    if (it->getCleanup() == "number")
		ret.push_front(it);
	}

	size_t num = 0;
	size_t num_important = 0;

	list<ProxySnapshots::iterator>::iterator it = ret.begin();
	while (it != ret.end())
	{
	    bool keep = false;

	    if (num_important < parameters.limit_important.value(value) && is_important(*it))
	    {
		++num_important;
		keep = true;
	    }
	    if (num < parameters.limit.value(value))
	    {
		++num;
		keep = true;
	    }

	    if (keep)
		it = ret.erase(it);
	    else
		++it;
	}

	ret.reverse();

	return ret;
    }
};



#undef time
int main(){
 unsigned count; NumberParameters p; ProxySnapshots s; ProxyCleanable c;
 if(!(cin>>count>>p.limit.n>>p.limit_important.n>>p.min_age>>fixture_now>>s.default_id>>s.active_id))return 2;
 for(unsigned i=0;i<count;i++){
  Snapshot x; int important,type;
  if(!(cin>>x.num>>x.date>>x.cleanup>>important>>type>>x.pair))return 3;
  x.type=static_cast<SnapshotType>(type);
  if(important)x.userdata["important"]="yes";
  s.rows.push_back(x);
 }
 NumberCleaner cleaner(c,false,p);
 auto result=cleaner.run(s);
 cout<<"["; bool first=true;
 for(auto it:result){if(!first)cout<<",";first=false;cout<<it->getNum();}
 cout<<"]\n";
 return 0;
}
