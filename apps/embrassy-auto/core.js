"use strict";
(function(root){
  function estimate({price,deposit,rate,months,running,subscription}){
    if (![price,deposit,rate,months,running,subscription].every(Number.isFinite) ||
        price<1 || price>1000000 || deposit<0 || deposit>price || rate<0 || rate>100 ||
        !Number.isInteger(months) || months<1 || months>120 || running<0 || running>100000 ||
        subscription<0 || subscription>100000) throw new RangeError("Invalid planning values");
    const principal=price-deposit,r=rate/1200;
    const payment=r===0?principal/months:principal*r/(-Math.expm1(-months*Math.log1p(r)));
    return {principal,payment,interest:Math.max(0,payment*months-principal),monthlyTotal:payment+running,subscription};
  }
  if(typeof module==="object"&&module.exports) module.exports={estimate};
  else root.MobilityCore={estimate};
})(typeof globalThis!=="undefined"?globalThis:this);
