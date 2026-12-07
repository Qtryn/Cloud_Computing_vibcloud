#include "../src/features.h"
#include <iostream>
#include <iomanip>
int main(){float x[500][3],f[33];for(auto &row:x)for(float &v:row)if(!(std::cin>>v))return 1;extract_features(x,f);std::cout<<std::setprecision(10);for(float v:f)std::cout<<v<<'\n';}
