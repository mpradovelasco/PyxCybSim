within;

package CombiTimeTableSmoke
  "Small explicit wrappers for direct OpenModelica input trajectory smoke tests."

  model TableSignal
    "Expose column 2 of a tableOnFile CombiTimeTable as y."
    parameter String inputFileName = "";
    parameter String inputTableName = "u_in";
    Modelica.Blocks.Sources.CombiTimeTable table(
      tableOnFile=true,
      table=[0, 0; 1, 0],
      fileName=inputFileName,
      tableName=inputTableName,
      columns={2},
      smoothness=Modelica.Blocks.Types.Smoothness.ConstantSegments,
      extrapolation=Modelica.Blocks.Types.Extrapolation.HoldLastPoint,
      verboseRead=false);
    output Real y;
  equation
    y = table.y[1];
  end TableSignal;
end CombiTimeTableSmoke;
