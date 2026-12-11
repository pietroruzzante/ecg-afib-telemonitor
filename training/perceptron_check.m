
for i=0:5
    x1 = input('Valore StDev: ');
    x2 = input('Valore BPM: ');
    x1 = x1*10;
    x2 = x2/100;

    w1 = 4.41792;
    w2 = 1.67216;
    b = -5.02631;
    
    y = w1*x1+w2*x2+b;
    
    if y>0.5
        prediction = 1;
    elseif y<0.5
        prediction = 0;
    end

    if prediction == 1
        disp('Possibile fibrillazione atriale identificata')
    elseif prediction == 0
        disp('Nessuna fibrillazione atriale identificata')
    end

end