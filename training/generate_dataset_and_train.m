clear all
close all
clc

% 
% ma0 = 0.06;
% ma1 = 0.20;
% mb0 = 80;
% mb1 = 110;
% a0 = abs(ma0 + 0.01*randn(100,1));
% a1 = abs(ma1 + 0.030*randn(100,1));
% b0 = abs(mb0 + 10*randn(100,1));
% b1 = abs(mb1 + 15*randn(100,1));
% 
% dataset(1:100,1) = a0;
% dataset(101:200,1) = a1;
% dataset(1:100,2) = b0;
% dataset(101:200,2) = b1;
% dataset(:,2) = dataset(:,2)./100; %Normalizzazione
% for i = 1:200
%     if (dataset(i,1)>0.12) && (dataset(i,2)>0.90)
%         dataset(i,3) = 1;
%     else
%         dataset(i,3) = 0;
%     end
% end
% save('trainingDataset.mat')
P(:,1) = trainingDataset(:,1);
P(:,2) = trainingDataset(:,2);
T = trainingDataset(:,3);
P = P';
T = T';
plotpv(P,T)
% 
% net = perceptron;
% net.trainParam.epochs = 1000;
% net = train(net,P,T);
% w = net.iw{1,1};
% b = net.b{1};

plotpv(P,T)
plotpc(net.iw{1,1},net.b{1})
S = [[0.1245 1.0745];
    [0.1145 1.1450];
    [0.0145 0.7645];
    [0.0945 0.6645];
    [0.1565 1.2445];
    [0.1045 0.7645];
    [0.1645 1.2150];
    [0.1298 0.9945];
    [0.0145 0.8645];
    [0.1965 1.5445]];
S = S';
yt = [1,0,0,0,1, 0,1,1,0,1];
y = sim(net, S);
confusionchart(yt,y)
