#pragma once
#include <cmath>
// Reference DFT implementation for feature parity; benchmark on ESP32 before production.
// 500 samples in g, 33 outputs, axis-major. No heap allocations.
inline void extract_features(const float x[500][3],float out[33]) {
    constexpr int N=500; constexpr double PI=3.14159265358979323846;
    constexpr int bands[9]={0,10,25,50,75,100,150,200,251};
    double win[N], sumw2=0;
    for(int i=0;i<N;i++){win[i]=.5-.5*std::cos(2*PI*i/(N-1));sumw2+=win[i]*win[i];}
    for(int a=0;a<3;a++){
        double mean=0;for(int i=0;i<N;i++)mean+=x[i][a];mean/=N;
        double y[N],sq=0,peak=0;
        for(int i=0;i<N;i++){double z=x[i][a]-mean;sq+=z*z;peak=std::fmax(peak,std::fabs(z));y[i]=z*win[i];}
        double rms=std::sqrt(sq/N); int off=a*11;out[off]=rms;out[off+1]=peak;out[off+2]=peak/std::fmax(rms,1e-8);
        for(int b=0;b<8;b++){double power=0;for(int k=bands[b];k<bands[b+1];k++){
            double cr=std::cos(2*PI*k/N),ci=-std::sin(2*PI*k/N),wr=1,wi=0,re=0,im=0;
            for(int i=0;i<N;i++){re+=y[i]*wr;im+=y[i]*wi;double nr=wr*cr-wi*ci;wi=wr*ci+wi*cr;wr=nr;}
            power+=(re*re+im*im)*(k==0||k==N/2?1:2)/(N*sumw2);
        }out[off+3+b]=power;}
    }
}
